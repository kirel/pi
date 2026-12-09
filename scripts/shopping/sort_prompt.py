"""Shared contract of the n8n background sorter (prompt, schema and request).

deploy_rules_sorter.py embeds SORT_PROMPT into the n8n Pick node, whose
JavaScript builds the same request as build_request(); the benchmark in
scripts/benchmark_shopping_sort.py uses build_request() directly so both stay
comparable. Change all three together and bump PROTOCOL.
"""
import json

PROTOCOL = 'shopping-sort/v2'
# Items per classification request. Reasoning alone can take >4k tokens for four
# items and eight-item batches omitted assignments in the 2026-12-09 benchmark;
# the rest of a backlog waits for the next run.
MAX_ITEMS = 4
SORT_PROMPT = (
    'Du sortierst neue Artikel der gemeinsamen Einkaufsliste in die vorhandenen Sektionen (Bereiche im Supermarkt '
    'oder Geschäfte). Die Haushaltsregeln haben immer Vorrang vor deinem Allgemeinwissen. Die bereits einsortierten '
    'Artikel zeigen, wie der Haushalt sortiert. Gib für jeden Artikel genau eine Sektion aus der Liste zurück. '
    'Gib nur dann einen leeren String zurück, wenn eine Regel verlangt, dass der Artikel ohne Sektion bleibt. '
    'Was in keinen Bereich passt, kommt nach "Woanders".')


def build_request(model, sections, rules, examples, items, max_tokens=6000):
    """items: [{id, artikel, details}] -> OpenAI chat request identical to the n8n Pick node."""
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['assignments'], 'properties': {
        'assignments': {'type': 'array', 'minItems': len(items), 'maxItems': len(items), 'items': {
            'type': 'object', 'additionalProperties': False, 'required': ['id', 'section'], 'properties': {
                'id': {'type': 'string', 'enum': [i['id'] for i in items]},
                'section': {'type': 'string', 'enum': [*sections, '']}}}}}}
    user = {'sektionen': sections, 'regeln': rules, 'bereits_einsortiert': examples,
            'neue_artikel': [{'id': i['id'], 'artikel': i['artikel'], 'details': i.get('details', '')} for i in items]}
    return {'model': model, 'max_tokens': max_tokens,
            'messages': [{'role': 'system', 'content': SORT_PROMPT},
                         {'role': 'user', 'content': json.dumps(user, ensure_ascii=False, separators=(',', ':'))}],
            'response_format': {'type': 'json_schema',
                                'json_schema': {'name': 'sortierung', 'strict': True, 'schema': schema}}}
