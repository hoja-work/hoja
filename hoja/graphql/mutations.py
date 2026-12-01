"""GraphQL mutation strings.

Mutations that modify state. All return `success` and the affected entity
so we can echo the result back to the user.
"""

from hoja.graphql.fragments import (
    DECISION_FIELDS,
    CYCLE_CORE,
    LABEL_CORE,
    PROJECT_CORE,
    STATE_CORE,
    TASK_CORE,
    TASK_FULL,
    USER_CORE,
    assemble,
)

# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

ISSUE_CREATE = (
    """
    mutation TaskCreate($input: TaskCreateInput!) {
      taskCreate(input: $input) {
        success
        task { ...TaskFull }
      }
    }
    """
    + assemble(TASK_FULL, TASK_CORE, USER_CORE, STATE_CORE, PROJECT_CORE, CYCLE_CORE, LABEL_CORE)
)

ISSUE_UPDATE = (
    """
    mutation TaskUpdate($id: String!, $input: TaskUpdateInput!) {
      taskUpdate(id: $id, input: $input) {
        success
        task { ...TaskCore parent { id identifier title } }
      }
    }
    """
    + assemble(TASK_CORE, USER_CORE, STATE_CORE)
)

ISSUE_DELETE = """
    mutation TaskDelete($id: String!) {
      taskDelete(id: $id) {
        success
      }
    }
    """

ISSUE_ARCHIVE = """
    mutation TaskArchive($id: String!) {
      taskArchive(id: $id) {
        success
      }
    }
    """

# ---------------------------------------------------------------------------
# Comments
# ---------------------------------------------------------------------------

COMMENT_CREATE = """
    mutation CommentCreate($input: CommentCreateInput!) {
      commentCreate(input: $input) {
        success
        comment {
          id
          body
          url
          createdAt
        }
      }
    }
    """

COMMENT_UPDATE = """
    mutation CommentUpdate($id: String!, $input: CommentUpdateInput!) {
      commentUpdate(id: $id, input: $input) {
        success
        comment {
          id
          body
          url
          updatedAt
        }
      }
    }
    """

COMMENT_DELETE = """
    mutation CommentDelete($id: String!) {
      commentDelete(id: $id) {
        success
      }
    }
    """

# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

LABEL_CREATE = (
    """
    mutation TaskLabelCreate($input: TaskLabelCreateInput!) {
      taskLabelCreate(input: $input) {
        success
        label { ...TaskLabelCore }
      }
    }
    """
    + assemble(LABEL_CORE)
)

LABEL_DELETE = """
    mutation TaskLabelDelete($id: String!) {
      taskLabelDelete(id: $id) {
        success
      }
    }
    """

# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

PROJECT_CREATE = (
    """
    mutation ProjectCreate($input: ProjectCreateInput!) {
      projectCreate(input: $input) {
        success
        project { ...ProjectCore }
      }
    }
    """
    + assemble(PROJECT_CORE)
)

PROJECT_UPDATE = (
    """
    mutation ProjectUpdate($id: String!, $input: ProjectUpdateInput!) {
      projectUpdate(id: $id, input: $input) {
        success
        project { ...ProjectCore }
      }
    }
    """
    + assemble(PROJECT_CORE)
)

PROJECT_ARCHIVE = """
    mutation ProjectArchive($id: String!) {
      projectArchive(id: $id) {
        success
      }
    }
    """

DECISION_CREATE = (
    """
    mutation TaskDecisionCreate($input: TaskDecisionCreateInput!) {
      taskDecisionCreate(input: $input) {
        success
        decision {
          """
    + DECISION_FIELDS
    + """
        }
      }
    }
    """
)

DECISION_ANSWER = (
    """
    mutation TaskDecisionAnswer($id: String!, $input: TaskDecisionAnswerInput!) {
      taskDecisionAnswer(id: $id, input: $input) {
        success
        replayed
        decision {
          """
    + DECISION_FIELDS
    + """
        }
      }
    }
    """
)

DECISION_CANCEL = (
    """
    mutation TaskDecisionCancel($id: String!) {
      taskDecisionCancel(id: $id) {
        success
        decision {
          """
    + DECISION_FIELDS
    + """
        }
      }
    }
    """
)
