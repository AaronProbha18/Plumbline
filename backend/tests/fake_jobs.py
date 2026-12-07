class FakeJobRunner:
    """Records submits instead of running a job; `fail` makes `submit` raise it."""

    def __init__(self, fail=None):
        self.submitted, self.fail = [], fail

    def submit(self, kind, payload):
        if self.fail:
            raise self.fail
        self.submitted.append((kind, payload))
        return "job_x", True

    def status(self, job_id):
        return None
