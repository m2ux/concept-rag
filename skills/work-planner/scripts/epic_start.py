"""An initiative's Epic start: declaration, the one home of reading and checking it.

Epic Start Declaration in artifacts/initiative-issue-body.md states the declaration's form, and Epic Start in
artifacts/epic.md what it opens. This module reads the declaration (starts_reviewed) and checks it (faults).
"""
from body_text import label_lines, malformed_label

_LABEL = {'label': 'Epic start'}
REVIEWED = 'reviewed'


def starts_reviewed(initiative: dict) -> bool:
    """Whether the initiative's epics start from a reviewed prerequisite: its Overview holds the line
    Epic start: `reviewed`. A line of any other form declares nothing, and without the line each epic waits
    for its prerequisites to merge."""
    return REVIEWED in label_lines(initiative.get('body') or '', **_LABEL)[0]


def faults(initiative: dict) -> list[str]:
    """Each fault of the initiative's Epic start: lines: a line opening with the label in another form,
    quoted as written, another value, and a repeated line."""
    values, malformed = label_lines(initiative.get('body') or '', **_LABEL)
    found = [malformed_label(line, _LABEL['label'], 'epic start', REVIEWED) for line in malformed]
    found += [f'Epic start: `{value}` names no epic start; it is {REVIEWED}, or no line where each epic waits '
              'for the merge' for value in values if value != REVIEWED]
    if values.count(REVIEWED) > 1:
        found.append(f'Epic start: `{REVIEWED}` repeats; an initiative declares it once')
    return found
