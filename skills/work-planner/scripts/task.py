"""The task kind, as artifacts/task-body.md states it.

An issue whose title opens with a plan tag naming a task, [I07:E00:W01], or one labelled type:task whatever
its plan tag's depth, is a task: one pull request's worth of work on its epic. This module supplies the
task kind to the script registry, kinds.py, and only the registry imports it.
"""
from initiative_branch import epic_base
from issue_records import label_names
from kinds import Review, Tips, unit_review
from title_tags import levels, plan_tag


def tag(item: dict) -> str | None:
    """The [I07:E00:W01] tag a task's title opens with."""
    return plan_tag(item, 2)


def unit() -> bool:
    """A task is delivered within its epic's unit."""
    return False


def claims(issue: dict) -> bool:
    """An issue whose plan tag names a task, or one labelled type:task whose plan tag names fewer levels,
    since a task's type label selects it whatever the tag's depth."""
    found = levels(issue.get('title') or '')
    return found == 2 or (found is not None and found < 2 and 'type:task' in label_names(issue))


def level() -> int | None:
    return 2


def body_artifact() -> str:
    return 'task-body.md'


def plan_body() -> bool:
    return True


def themed() -> bool | None:
    """A task's theme is its epic's."""
    return None


def non_goals() -> str:
    """Non-goals belong to the initiative."""
    return ('Non-Goals belong to the initiative: lift any that bound it into the '
            "initiative's Non-Goals, then remove the section")


def title_rest(title: str) -> str | None:
    return None


def reviews(pull: dict) -> bool:
    """A pull request into an epic base from a branch that is none delivers tasks, whatever its title names."""
    base, head = ((pull.get(tip) or {}).get('ref') or '' for tip in ('base', 'head'))
    return bool(epic_base(base)) and not epic_base(head)


def review(tips: Tips) -> Review:
    """A task's pull request is reviewed for its change alone."""
    return unit_review(tips)
