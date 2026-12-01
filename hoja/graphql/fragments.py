"""Reusable GraphQL fragments.

These keep our queries DRY and our model deserialization predictable —
if a model expects a field, the fragment selects it.
"""

USER_CORE = """
fragment UserCore on User {
  id
  name
  displayName
  email
  active
  isMe
  avatarUrl
  avatarSeed
}
"""

TEAM_CORE = """
fragment TeamCore on Team {
  id
  name
  key
  description
  color
  icon
  visibility
  parentTeamId
  timezone
}
"""

STATE_CORE = """
fragment StateCore on WorkflowState {
  id
  name
  color
  description
  position
  type
}
"""

# TaskLabel: the label row a task read returns. (The Python model is still IssueLabel;
# the alias surface names the type TaskLabel.)
LABEL_CORE = """
fragment TaskLabelCore on TaskLabel {
  id
  name
  color
  description
}
"""

PROJECT_CORE = """
fragment ProjectCore on Project {
  id
  name
  description
  slugId
  icon
  color
  state
  progress
  startDate
  targetDate
  url
}
"""

CYCLE_CORE = """
fragment CycleCore on Cycle {
  id
  name
  number
  startsAt
  endsAt
  completedAt
  progress
}
"""

# The row a task read returns. The field list is shared with a saved view's rows
# (`view.issues`), which Hoja Cloud types Task and a self-hosted hoja-serve still types
# Issue; selecting the fields inline there, without a type condition, works on both.
TASK_CORE_FIELDS = """
  id
  identifier
  title
  priority
  priorityLabel
  estimate
  url
  branchName
  number
  createdAt
  updatedAt
  dueDate
  completedAt
  canceledAt
  startedAt
  state { ...StateCore }
  assignee { ...UserCore }
  creator { ...UserCore }
  team { id key name }
"""

TASK_CORE = (
    """
fragment TaskCore on Task {"""
    + TASK_CORE_FIELDS
    + """}
"""
)

TASK_FULL = """
fragment TaskFull on Task {
  ...TaskCore
  description
  project { ...ProjectCore }
  cycle { ...CycleCore }
  parent { id identifier title }
  labels { nodes { ...TaskLabelCore } }
  subscribers { nodes { ...UserCore } }
}
"""

PAGE_INFO = """
fragment PageInfoCore on PageInfo {
  hasNextPage
  hasPreviousPage
  startCursor
  endCursor
}
"""


def assemble(*fragments: str) -> str:
    """Join a set of fragments deduplicating by name."""
    seen: set[str] = set()
    parts: list[str] = []
    for frag in fragments:
        # crude fragment name extraction
        name = frag.split("fragment ", 1)[1].split(" ", 1)[0]
        if name in seen:
            continue
        seen.add(name)
        parts.append(frag.strip())
    return "\n\n".join(parts)

# A decision's readable shape, shared by every decision query and mutation so the model
# deserializes the same fields everywhere (docs/decisions.md).
DECISION_FIELDS = """
  id
  question
  options
  context
  status
  answered
  askedByAgent
  askedBy { id name email }
  answer
  chosenOption
  answeredBy { id name email }
  answeredAt
  createdAt
  updatedAt
"""
