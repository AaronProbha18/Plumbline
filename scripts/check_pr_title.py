"""PR-title check: the squash-merge title must follow the commit subject format.

CI passes the title in the PR_TITLE environment variable (see
.github/workflows/pr-title.yml).
"""

import os
import sys

from check_commit_msg import HELP, subject_error

error = subject_error(os.environ.get("PR_TITLE", ""))
if error:
    sys.exit(f"PR title: {error}\n{HELP}")
