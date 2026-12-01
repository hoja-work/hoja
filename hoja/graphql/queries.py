"""GraphQL query strings.

These return read-only data. Each query template includes the fragments
it needs at the bottom.
"""

from hoja.graphql.fragments import (
    CYCLE_CORE,
    DECISION_FIELDS,
    LABEL_CORE,
    PAGE_INFO,
    PROJECT_CORE,
    STATE_CORE,
    TASK_CORE,
    TASK_CORE_FIELDS,
    TASK_FULL,
    TEAM_CORE,
    USER_CORE,
    assemble,
)

# ---------------------------------------------------------------------------
# Viewer / Me
# ---------------------------------------------------------------------------

VIEWER = (
    """
    query Viewer {
      viewer {
        ...UserCore
        admin
        url
        timezone
        statusEmoji
        statusLabel
      }
    }
    """
    + assemble(USER_CORE)
)

# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------

TEAMS = (
    """
    query Teams($first: Int = 50, $after: String) {
      teams(first: $first, after: $after) {
        nodes { ...TeamCore }
        pageInfo { ...PageInfoCore }
      }
    }
    """
    + assemble(TEAM_CORE, PAGE_INFO)
)

TEAM_BY_KEY = (
    """
    query TeamByKey($key: String!) {
      teams(filter: { key: { eq: $key } }, first: 1) {
        nodes { ...TeamCore }
      }
    }
    """
    + assemble(TEAM_CORE)
)

TEAM_STATES = (
    """
    query TeamStates($teamId: String!) {
      team(id: $teamId) {
        id
        key
        name
        states {
          nodes { ...StateCore }
        }
      }
    }
    """
    + assemble(STATE_CORE)
)

TEAM_MEMBERS = (
    """
    query TeamMembers($teamId: String!, $first: Int = 100) {
      team(id: $teamId) {
        id
        key
        name
        members(first: $first) {
          nodes { ...UserCore }
        }
      }
    }
    """
    + assemble(USER_CORE)
)

# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

ISSUES_LIST = (
    """
    query Tasks($filter: TaskFilter, $first: Int = 50, $after: String, $orderBy: PaginationOrderBy) {
      tasks(filter: $filter, first: $first, after: $after, orderBy: $orderBy) {
        nodes { ...TaskCore }
        pageInfo { ...PageInfoCore }
      }
    }
    """
    + assemble(TASK_CORE, USER_CORE, STATE_CORE, PAGE_INFO)
)

ISSUE_BY_IDENTIFIER = (
    """
    query TaskByIdentifier($id: String!) {
      task(id: $id) {
        ...TaskFull
      }
    }
    """
    + assemble(TASK_FULL, TASK_CORE, USER_CORE, STATE_CORE, PROJECT_CORE, CYCLE_CORE, LABEL_CORE)
)

# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

PROJECTS_LIST = (
    """
    query Projects($filter: ProjectFilter, $first: Int = 50, $after: String) {
      projects(filter: $filter, first: $first, after: $after) {
        nodes { ...ProjectCore }
        pageInfo { ...PageInfoCore }
      }
    }
    """
    + assemble(PROJECT_CORE, PAGE_INFO)
)

PROJECT_BY_ID = (
    """
    query Project($id: String!) {
      project(id: $id) {
        ...ProjectCore
        lead { ...UserCore }
        creator { ...UserCore }
        members { nodes { ...UserCore } }
      }
    }
    """
    + assemble(PROJECT_CORE, USER_CORE)
)

# ---------------------------------------------------------------------------
# Cycles
# ---------------------------------------------------------------------------

TEAM_CYCLES = (
    """
    query TeamCycles($teamId: String!, $first: Int = 20) {
      team(id: $teamId) {
        id
        key
        cycles(first: $first) {
          nodes { ...CycleCore }
        }
        activeCycle { ...CycleCore }
      }
    }
    """
    + assemble(CYCLE_CORE)
)

# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

ISSUE_COMMENTS = (
    """
    query TaskComments($taskId: String!, $first: Int = 50) {
      task(id: $taskId) {
        id
        identifier
        comments(first: $first) {
          nodes {
            id
            body
            url
            createdAt
            updatedAt
            user { ...UserCore }
          }
        }
      }
    }
    """
    + assemble(USER_CORE)
)

# ---------------------------------------------------------------------------
# Workflow / Labels
# ---------------------------------------------------------------------------

ISSUE_LABELS = (
    """
    query TaskLabels($filter: TaskLabelFilter, $first: Int = 100) {
      taskLabels(filter: $filter, first: $first) {
        nodes { ...TaskLabelCore }
      }
    }
    """
    + assemble(LABEL_CORE)
)

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

# searchTasks returns a TaskConnection; the row shape is the task's own.
SEARCH_ISSUES = (
    """
    query SearchTasks($term: String!, $first: Int = 20) {
      searchTasks(term: $term, first: $first) {
        nodes {
          id
          identifier
          title
          priority
          priorityLabel
          url
          number
          createdAt
          updatedAt
          state { ...StateCore }
          assignee { ...UserCore }
          team { id key name }
        }
      }
    }
    """
    + assemble(USER_CORE, STATE_CORE)
)

# ---------------------------------------------------------------------------
# Decisions (docs/decisions.md)
# ---------------------------------------------------------------------------

ISSUE_DECISIONS = (
    """
    query TaskDecisions($taskId: String!, $status: String) {
      taskDecisions(taskId: $taskId, status: $status) {
        """
    + DECISION_FIELDS
    + """
      }
    }
    """
)

ISSUE_DECISION = (
    """
    query TaskDecision($id: String!) {
      taskDecision(id: $id) {
        """
    + DECISION_FIELDS
    + """
      }
    }
    """
)

# ---------------------------------------------------------------------------
# Saved views (docs/views.md)
# ---------------------------------------------------------------------------

ISSUE_VIEWS = """
query IssueViews {
  views(kind: "issue") { id name slugId kind }
}
"""
# ``kind`` is the stored saved_view discriminator, not a field name: Hoja Cloud still
# accepts "issue" for task views after ADR-007 P4 (its kinds are issue, project, goal).

# The cycles a ``CycleFilter`` selects, so ``--view --cycle current`` can name them by id.
CYCLE_IDS = """
query CycleIds($filter: CycleFilter, $first: Int) {
  cycles(filter: $filter, first: $first) { nodes { id } }
}
"""

# ``View.issues`` is the saved view's row member and keeps its name: the model is a
# row set, not a task field, and ADR-007 P5 renamed nothing on it. It takes a
# view-grammar ``filter`` (the shape ``hoja.filters`` builds) and ANDs it with the
# saved view's filters, scope and display; the server refuses what it cannot parse,
# by path.
VIEW_ISSUES = (
    """
    query ViewIssues($id: String!, $first: Int, $after: String, $filter: JSON) {
      view(id: $id) {
        issues(first: $first, after: $after, filter: $filter) {
          nodes {"""
    + TASK_CORE_FIELDS
    + """}
          pageInfo { ...PageInfoCore }
        }
      }
    }
    """
    + assemble(USER_CORE, STATE_CORE, PAGE_INFO)
)
