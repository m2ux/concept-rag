"""An initiative's Epic start: declaration, the one home of reading and checking it.

Epic Start Declaration in artifacts/initiative-issue-body.md states the declaration's form, and Epic Start and
Task Start in artifacts/epic.md what each value opens. This module reads the declaration (start) and checks it
(faults).
"""
from body_text import label_lines, malformed_label

_LABEL = {'label': 'Epic start'}
REVIEWED, MERGED = 'reviewed', 'merged'
STARTS = (REVIEWED, MERGED)  # the later start first


def start(initiative: dict) -> str:
    """What the initiative's epics and tasks start from, the value of its Overview's Epic start: `<value>` line:
    REVIEWED, a prerequisite epic handed off, or MERGED, each needed task merged into its own epic's base.
    Empty with no such line, and each epic waits for its prerequisites to merge. A line of any other form
    declares nothing, and of two values, a fault, the later start holds."""
    declared = label_lines(initiative.get('body') or '', **_LABEL)[0]
    return next((value for value in STARTS if value in declared), '')


def faults(initiative: dict) -> list[str]:
    """Each fault of the initiative's Epic start: lines: a line opening with the label in another form,
    quoted as written, another value, and a second line."""
    values, malformed = label_lines(initiative.get('body') or '', **_LABEL)
    choice = ' or '.join(STARTS)
    found = [malformed_label(line, _LABEL['label'], 'epic start', f'<{choice}>') for line in malformed]
    found += [f'Epic start: `{value}` names no epic start; it is {choice}, or no line where each epic waits '
              'for the merge' for value in values if value not in STARTS]
    if len(declared := [value for value in values if value in STARTS]) > 1:
        found.append(f"Epic start: {', '.join(f'`{value}`' for value in declared)}: an initiative declares it once")
    return found
