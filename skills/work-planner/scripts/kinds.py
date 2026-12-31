"""The script registry: each kind of work the Registration in artifacts/work-kind.md lists, mapped to the module that supplies it.

Each registered module holds its kind's selection, title, label, body and table rules, and, for a kind
whose issues are delivery units of their own, its delivery rules. It supplies the operations of the Kind
interface it needs, with the inputs and results stated there; Defaults answers each operation a module
supplies nothing for, as a delivery unit selected by its title's tag alone. A general script selects an
issue's kind with select, or a delivery unit's with kind_of, and reaches the kind's logic through
interface; it imports no kind module and names no kind.
"""
import re
from importlib import import_module
from typing import NamedTuple, Protocol

from issue_records import Key

# The status board_status gives an item that leaves its theme board.
OFF_BOARD = 'off the board'


class Review(NamedTuple):
    """What keeps an agent review record current for one pull request."""

    # Each review record field, and the value it holds while the record is current for the pull request.
    current: dict[str, object]
    # Whether a head that has only taken its base in since the recorded one keeps the record current.
    follows_base: bool = False


class Tips(NamedTuple):
    """A pull request's validated tips: its head and base SHAs and its base branch."""

    head: str
    base: str
    base_ref: str


# Each kind of work, by the name a report gives it, mapped to the module in this folder that supplies it,
# in the order select asks each whether it claims an issue.
KINDS = {'proposal': 'proposal', 'task': 'task', 'initiative': 'initiative', 'epic': 'epic', 'hot-fix': 'hotfix',
         'issue': 'standalone'}


class Kind(Protocol):
    """The operations every kind module supplies, each accepting the inputs and returning the results
    stated here. A kind constrains only its own fields."""

    def unit(self) -> bool:
        """Whether an issue of the kind is a delivery unit of its own, outside any initiative, selected by
        its title's tag alone: delivered by the pull requests delivering_pulls gives, with its own board
        status and unit state."""

    def claims(self, issue: dict) -> bool:
        """Whether the issue is of the kind, select asking each kind in registry order."""

    def level(self) -> int | None:
        """How many levels the kind's plan tag names below its initiative, [I07] 0, [I07:E00] 1 and
        [I07:E00:W01] 2, or None for a kind outside any initiative."""

    def rows(self) -> str | None:
        """What the rows of the kind's Work Breakdown deliver, tasks or epics, or None when its body
        holds no Work Breakdown rows of delivery."""

    def body_artifact(self) -> str:
        """The artifact whose Template the kind's body follows."""

    def plan_body(self) -> bool:
        """Whether the kind's body is a plan's, a proposal or a kind of an initiative's plan, so one holding
        more of another plan level's template sections than its own follows the wrong template."""

    def type_label(self) -> str | None:
        """The type:* label the kind's issue carries, or None for a kind carrying none."""

    def themed(self) -> bool | None:
        """Whether the kind's issue carries a theme:* label: True when it must, False when it must not,
        None when either stands."""

    def non_goals(self) -> str:
        """Why the kind's body holds no Non-Goals section, as the fault a body holding one reports, or ''
        when its body may hold one."""

    def title_rest(self, title: str) -> str | None:
        """The title after the kind's tag, the name and subtitle a kind outside any initiative checks, or
        None for a kind whose title the plan tag shapes."""

    def title_faults(self, issue: dict) -> list[str]:
        """Each condition of the kind's title the issue fails that no other kind carries; empty when none."""

    def criteria_faults(self, lines: list[str]) -> list[str] | None:
        """Each fault of the kind's acceptance criteria lines, or None for a kind holding its criteria to
        the shared rule of one invariant each."""

    def coverage_faults(self, cited: list[tuple[str, set[int]]]) -> list[str]:
        """Each fault the kind finds in its rows' Coverage, given each row id and the criteria it cites."""

    def table_faults(self, table: str) -> list[str]:
        """Each fault the kind finds in its Work Breakdown table's text beside the shared table rules."""

    def row_form(self) -> re.Pattern | None:
        """The form a row id of the kind's Work Breakdown takes, or None for a body with no row ids."""

    def dependency_form(self) -> re.Pattern | None:
        """The form each entry of the kind's Depends on cells takes, or None for a body with none."""

    def project_reads(self) -> str:
        """What a format run of the kind reads from its --project checkouts: branches, the long-lived
        branches config/branches declares, from one checkout of each repository holding an epic;
        criteria, the criteria config/required-criteria.json requires, from one checkout; or '' for none."""

    def tag(self, item: dict) -> str | None:
        """The kind's tag an issue's or pull request's title opens with, or None when it opens with none."""

    def labels(self, issue: dict) -> list[str]:
        """The labels the issue carries beside type:<kind> and its theme:* label. Each excludes any other
        label of its scope, the text up to its first colon."""

    def faults(self, issue: dict) -> list[str]:
        """Each condition of the kind's body the issue fails that no other kind carries; empty when none."""

    def target(self, issue: dict) -> str:
        """The long-lived branch the issue's work lands on, or '' when its body names none."""

    def board_status(self, issue: dict, held: str | None, delivering: list[dict],
                     reviews: list[dict], project: str = '') -> str | None:
        """The theme board Status the issue holds, given the Status it holds now (None off the board), its
        delivering pull requests, the published agent review records and the checkout a head that only took its
        base in is read from: a Status name, OFF_BOARD when it
        leaves the board, or None when the kind sets none."""

    def linking_pulls(self, prs: list[dict], key: Key) -> list[dict]:
        """The pull requests whose Development field links the issue at key, by number."""

    def delivery_fault(self, pull: dict, key: Key, issue: dict) -> str:
        """Why the pull request does not deliver the issue at key, or '' when it does."""

    def delivering_pulls(self, prs: list[dict], key: Key, issue: dict) -> list[dict]:
        """The pull requests that deliver the issue at key, as delivery_fault tests each, by number."""

    def unit_state(self, issue: dict, held: str | None, linking: list[dict], delivering: list[dict]) -> str | None:
        """Where the issue's delivery unit stands, given its held Status and its linking and delivering pull
        requests: unrecorded, running, hold or unit, or None when the issue is no delivery unit."""

    def issue_fields(self, body: str) -> list[str]:
        """The heading of each section of a pull request body holding a line of a field only the kind's issue
        carries, in body order, each once; empty when none does."""

    def reviews(self, pull: dict) -> bool:
        """Whether the pull request is one whose records the kind's review operation keeps current, review_of
        asking each kind in registry order."""

    def review(self, tips: Tips) -> Review:
        """What keeps a record current for a pull request of the kind, given its validated tips."""


def integration_review(tips: Tips) -> Review:
    """Currency of a pull request that integrates a whole branch into its target: a record names the head and
    the target it was read against."""
    return Review({'head': tips.head, 'base': tips.base})


def unit_review(tips: Tips) -> Review:
    """Currency of a delivery unit's own pull request, reviewed for its change alone: a record names the head
    and the base branch, and holds while that branch moves on or is only taken in."""
    return Review({'head': tips.head, 'base_ref': tips.base_ref}, follows_base=True)


class Defaults:
    """The answer to each Kind operation a module supplies nothing for: those of a delivery unit selected by
    its title's tag alone, outside any initiative, taking the standalone body with a theme."""

    def __init__(self, name: str, module):
        self.name = name
        self.module = module

    def unit(self) -> bool:
        return True

    def claims(self, issue: dict) -> bool:
        return bool(self.module.tag(issue))

    def level(self) -> int | None:
        return None

    def rows(self) -> str | None:
        return None

    def body_artifact(self) -> str:
        return 'standalone-body.md'

    def plan_body(self) -> bool:
        return False

    def type_label(self) -> str | None:
        return f'type:{self.name}'

    def themed(self) -> bool | None:
        return True

    def non_goals(self) -> str:
        return f'Non-Goals: a {self.name} states its boundary in the Proposal'

    def title_rest(self, title: str) -> str | None:
        tag = self.module.tag({'title': title})
        return title.removeprefix(f'[{tag}]') if tag else title

    def title_faults(self, issue: dict) -> list[str]:
        return []

    def criteria_faults(self, lines: list[str]) -> list[str] | None:
        return None

    def coverage_faults(self, cited: list[tuple[str, set[int]]]) -> list[str]:
        return []

    def table_faults(self, table: str) -> list[str]:
        return []

    def row_form(self) -> re.Pattern | None:
        return None

    def dependency_form(self) -> re.Pattern | None:
        return None

    def project_reads(self) -> str:
        return ''

    def labels(self, issue: dict) -> list[str]:
        return []

    def faults(self, issue: dict) -> list[str]:
        return []

    def target(self, issue: dict) -> str:
        return ''

    def board_status(self, issue: dict, held: str | None, delivering: list[dict],
                     reviews: list[dict], project: str = '') -> str | None:
        return None

    def linking_pulls(self, prs: list[dict], key: Key) -> list[dict]:
        return []

    def delivery_fault(self, pull: dict, key: Key, issue: dict) -> str:
        return f'the {self.name} kind names no pull request that delivers #{key[1]}'

    def delivering_pulls(self, prs: list[dict], key: Key, issue: dict) -> list[dict]:
        return []

    def unit_state(self, issue: dict, held: str | None, linking: list[dict], delivering: list[dict]) -> str | None:
        return None

    def issue_fields(self, body: str) -> list[str]:
        return []

    def reviews(self, pull: dict) -> bool:
        return bool(self.module.tag(pull))

    def review(self, tips: Tips) -> Review:
        return integration_review(tips)


class Interface:
    """A kind's module, each Kind operation it supplies nothing for answered by Defaults."""

    def __init__(self, name: str, module):
        self.module = module
        self.defaults = Defaults(name, module)

    def __getattr__(self, operation: str):
        found = getattr(self.module, operation, None)
        return found if found is not None else getattr(self.defaults, operation)


def interface(kind: str) -> Kind:
    """The named kind's operations, as its module supplies them or Defaults answers them; a name KINDS
    does not hold raises KeyError."""
    return Interface(kind, import_module(KINDS[kind]))


def select(issue: dict) -> str | None:
    """The name of the first kind, in registry order, that claims the issue, or None when none does."""
    return next((kind for kind in KINDS if interface(kind).claims(issue)), None)


def kind_of(item: dict) -> str | None:
    """The name of the delivery-unit kind, as its unit operation states it, whose tag the issue's or pull
    request's title opens with, or None when the title opens with no such kind's tag."""
    return next((kind for kind in KINDS if (found := interface(kind)).unit() and found.tag(item)), None)


def review_of(pull: dict, tips: Tips) -> Review:
    """What keeps a record current for the pull request, as the first kind, in registry order, that reviews it
    states, or integration_review when none does."""
    kind = next((found for name in KINDS if (found := interface(name)).reviews(pull)), None)
    return kind.review(tips) if kind else integration_review(tips)
