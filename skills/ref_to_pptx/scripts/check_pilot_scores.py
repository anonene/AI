#!/usr/bin/env python3
"""Check arithmetic and version binding for an independent single-slide PPT review."""

import argparse
import hashlib
import io
import json
from decimal import Decimal, DecimalException
from pathlib import Path
import re
import sys
from xml.etree import ElementTree
import zipfile

from verify_pptx import P, ordered_slides


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{field} needs nonempty text')
    return value


def reviewer_key(name):
    return ' '.join(name.split()).casefold()


def read_document(payload, field):
    def unique_object(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f'{field} has duplicate key {key!r}')
            result[key] = value
        return result

    document = json.loads(payload, parse_float=Decimal, object_pairs_hook=unique_object)
    if not isinstance(document, dict) or type(document.get('schema')) is not int or document['schema'] not in (1, 2):
        raise ValueError(f'{field} needs a JSON object with schema 1 or 2')
    return document


def numeric(value, field):
    if type(value) not in (int, Decimal) or not Decimal(value).is_finite():
        raise ValueError(f'{field} needs a finite number')
    return Decimal(value)


def bounded(value, upper, field, half_points=False):
    result = numeric(value, field)
    if not 0 <= result <= upper:
        raise ValueError(f'{field} must be between 0 and {upper}')
    if half_points and result % Decimal('0.5'):
        raise ValueError(f'{field} must use whole or half points')
    return result


def index_rows(rows, field):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f'{field} needs a nonempty list of rows')
    indexed = {}
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f'{field} row {number} must be an object')
        key = required_text(row.get('id'), f'{field} row {number}.id')
        if key in indexed:
            raise ValueError(f'{field} repeats item {key!r}')
        indexed[key] = row
    return indexed


def rubric_rows(rubric, family):
    normalized = {}
    for key, row in index_rows(rubric.get(family), f'rubric.{family}').items():
        required_text(row.get('criterion'), f'rubric.{family}.{key}.criterion')
        weight = numeric(row.get('weight'), f'rubric.{family}.{key}.weight')
        if weight <= 0 or type(row.get('critical')) is not bool:
            raise ValueError(f'rubric.{family}.{key} needs a positive weight and boolean critical')
        if rubric.get('schema') == 2 and family == 'similarity' and row['critical']:
            required_text(row.get('reference_region'), f'rubric.similarity.{key}.reference_region')
            required_text(row.get('failure_condition'), f'rubric.similarity.{key}.failure_condition')
        normalized[key] = (weight, row['critical'])
    return normalized


def score_rows(review, field, rubric):
    rows = index_rows(review.get(field), field)
    missing = rubric.keys() - rows.keys()
    extra = rows.keys() - rubric.keys()
    if missing or extra:
        raise ValueError(f'{field} IDs differ from rubric (missing {sorted(missing)}, extra {sorted(extra)})')

    weighted_points = Decimal(0)
    penalty, ceiling, low_items = 0, 100, 0
    critical_scores = {}
    for key, (weight, is_critical) in rubric.items():
        row = rows[key]
        score = bounded(row.get('score'), 5, f'{field}.{key}.score', half_points=True)
        required_text(row.get('evidence'), f'{field}.{key}.evidence')
        weighted_points += weight * score
        low_items += score <= 2
        if is_critical:
            critical_scores[key] = score
            if score <= 1:
                penalty += 10
                ceiling = min(ceiling, 66)
            elif score <= 2:
                penalty += 6
                ceiling = min(ceiling, 79)
            elif score <= Decimal('3.5'):
                penalty += 3
                ceiling = min(ceiling, 89)
        elif score <= 2:
            penalty += 2
    if low_items >= 3:
        ceiling = min(ceiling, 74)

    raw = weighted_points * 20 / sum(weight for weight, _ in rubric.values())
    final = max(Decimal(0), min(Decimal(ceiling), raw - penalty))
    return raw, penalty, ceiling, final, critical_scores


def check_hash(payload, expected, field):
    if not isinstance(expected, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', expected):
        raise ValueError(f'{field} needs a SHA-256 hex digest')
    if hashlib.sha256(payload).hexdigest() != expected.lower():
        raise ValueError(f'{field} no longer matches the recorded bytes')


def check_evidence(review, review_path):
    evidence = review.get('evidence')
    if not isinstance(evidence, dict):
        raise ValueError('review.evidence needs a reference crop, a PPT screenshot and a PPTX')
    for key in ('reference_crop', 'ppt_screenshot', 'pptx'):
        entry = evidence.get(key)
        if not isinstance(entry, dict):
            raise ValueError(f'evidence.{key} needs a path and sha256')
        path = Path(required_text(entry.get('path'), f'evidence.{key}.path'))
        if path.anchor:
            raise ValueError(f'evidence.{key}.path must be relative to the review JSON')
        payload = (review_path.parent / path).read_bytes()
        check_hash(payload, entry.get('sha256'), f'evidence.{key}.sha256')
        if key == 'pptx':
            with zipfile.ZipFile(io.BytesIO(payload)) as package:
                slides = ordered_slides(package)
                if len(slides) != 1:
                    raise ValueError('evidence.pptx must contain exactly one slide')
                slide = ElementTree.fromstring(package.read(slides[0]))
                if slide.tag != f'{{{P}}}sld' or '[Content_Types].xml' not in package.namelist():
                    raise ValueError('evidence.pptx must be a valid single-slide PowerPoint package')
        elif not payload.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff')):
            raise ValueError(f'evidence.{key} must be a PNG or JPEG')


def critical_similarity_failures(rubric, review, similarity, author):
    critical_ids = [key for key, (_, critical) in similarity.items() if critical]
    if not critical_ids:
        raise ValueError('rubric.similarity needs at least one critical item in schema 2')

    reference_review = rubric.get('reference_review')
    if not isinstance(reference_review, dict):
        raise ValueError('rubric.reference_review must be an object')
    reviewer = required_text(reference_review.get('reviewer'), 'rubric.reference_review.reviewer')
    if reviewer_key(reviewer) == reviewer_key(author):
        raise ValueError('The declared reference reviewer must differ from the author')
    reference_digest = required_text(
        reference_review.get('reference_crop_sha256'), 'rubric.reference_review.reference_crop_sha256',
    )
    if reference_digest.lower() != review['evidence']['reference_crop']['sha256'].lower():
        raise ValueError('rubric.reference_review.reference_crop_sha256 does not match the verified reference crop')

    observations = index_rows(reference_review.get('observations'), 'rubric.reference_review.observations')
    if observations.keys() != set(critical_ids):
        raise ValueError('rubric.reference_review.observations IDs must match the critical similarity IDs')

    # Candidate similarity IDs and evidence have already been checked by score_rows.
    candidate_rows = {row['id']: row for row in review['similarity']}
    failures = []
    for key in critical_ids:
        baseline = observations[key]
        required_text(baseline.get('evidence'), f'rubric.reference_review.observations.{key}.evidence')
        if type(baseline.get('passes')) is not bool:
            raise ValueError(f'rubric.reference_review.observations.{key}.passes must be boolean')
        if type(candidate_rows[key].get('passes')) is not bool:
            raise ValueError(f'review.similarity.{key}.passes must be boolean')
        if not baseline['passes']:
            failures.append(f'Reference fails critical similarity criterion: {key}')
        if not candidate_rows[key]['passes']:
            failures.append(f'PPTX fails critical similarity criterion: {key}')
    return failures


def check(rubric_path, review_path):
    rubric_bytes = rubric_path.read_bytes()
    rubric = read_document(rubric_bytes, 'rubric')
    review = read_document(review_path.read_bytes(), 'review')
    if rubric['schema'] != review['schema']:
        raise ValueError('rubric and review must use the same schema')
    if review.get('stage') != 'ppt':
        raise ValueError('review.stage must be ppt (HTML reviews do not verify a PPT)')
    reviewer = required_text(review.get('reviewer'), 'review.reviewer')
    author = required_text(rubric.get('author'), 'rubric.author')
    if reviewer_key(author) == reviewer_key(reviewer):
        raise ValueError('The declared reviewer must differ from the author')
    check_hash(rubric_bytes, review.get('rubric_sha256'), 'review.rubric_sha256')
    check_evidence(review, review_path)

    settings = rubric.get('thresholds')
    if not isinstance(settings, dict):
        raise ValueError('rubric.thresholds must be an object')
    limits = {
        key: bounded(settings.get(key), 100, f'rubric.thresholds.{key}')
        for key in ('min_quality', 'max_lag', 'min_similarity')
    }
    critical_minimum = bounded(settings.get('critical_min'), 5, 'rubric.thresholds.critical_min', half_points=True)
    quality = rubric_rows(rubric, 'quality')
    similarity = rubric_rows(rubric, 'similarity')
    tables = {
        'reference_quality': score_rows(review, 'reference_quality', quality),
        'candidate_quality': score_rows(review, 'candidate_quality', quality),
        'similarity': score_rows(review, 'similarity', similarity),
    }
    findings = review.get('unresolved_findings')
    if not isinstance(findings, list):
        raise ValueError('review.unresolved_findings must be a list')

    failures = [f'Unresolved finding: {required_text(problem, "finding")}' for problem in findings]
    if rubric['schema'] == 2:
        failures.extend(critical_similarity_failures(rubric, review, similarity, author))
    lag = max(Decimal(0), tables['reference_quality'][3] - tables['candidate_quality'][3])
    if tables['candidate_quality'][3] < limits['min_quality']:
        failures.append('Candidate quality is below min_quality')
    if lag > limits['max_lag']:
        failures.append('Candidate quality trails reference quality by more than max_lag')
    if tables['similarity'][3] < limits['min_similarity']:
        failures.append('Core similarity is below min_similarity')
    for key in ('candidate_quality', 'similarity'):
        for item, score in tables[key][4].items():
            if score < critical_minimum:
                failures.append(f'{key}.{item} is below critical_min')

    def display(value):
        return float(round(value, 2))

    return {
        'status': 'rejected' if failures else 'passed',
        'stage': 'ppt',
        'reviewer': reviewer,
        'scores': {
            key: {'raw': display(raw), 'penalty': penalty, 'cap': ceiling, 'final': display(final)}
            for key, (raw, penalty, ceiling, final, _) in tables.items()
        },
        'quality_lag': display(lag),
        'failures': failures,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    verify = actions.add_parser('check', help='Check a locked rubric and actual PPT review')
    verify.add_argument('--rubric', type=Path, required=True)
    verify.add_argument('--review', type=Path, required=True)
    verify.add_argument('--archive', type=Path, help='Project review-history directory for the independent score report')
    verify.add_argument('--response', type=Path, help='Markdown response to the prior score round')
    args = parser.parse_args()
    try:
        result = check(args.rubric, args.review)
        if args.archive:
            from review_archive import record, sha_bytes
            rubric, report = args.rubric.read_bytes(), args.review.read_bytes()
            revision = args.response.read_text(encoding='utf-8-sig') if args.response else ''
            record(args.archive, 'pilot-score', 'pilot', {'rubric_sha256': sha_bytes(rubric), 'report_sha256': sha_bytes(report)},
                   result['reviewer'], 'passed' if result['status'] == 'passed' else 'returned', report.decode('utf-8'),
                   requirements=result['failures'], response=revision, artifacts={'rubric': rubric.decode('utf-8')}, track_returns=True)
    except (OSError, ValueError, TypeError, KeyError, DecimalException, zipfile.BadZipFile, ElementTree.ParseError) as error:
        parser.exit(2, f'Invalid pilot review: {error}\n')
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(result['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
