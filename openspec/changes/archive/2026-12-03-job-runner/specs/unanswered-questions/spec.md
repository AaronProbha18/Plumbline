## MODIFIED Requirements

### Requirement: Re-check all

The Unanswered page SHALL offer Re-check all, which submits one server job for the open rows the page lists (the selected range, at most 100) and returns at once with a job id. The page SHALL poll the job and show and announce its progress, then a summary of how many questions are now answered and how many failed, refresh the list, and mark each failed row. Only one Re-check all SHALL run at a time: starting it while one is running SHALL return the running job's id. Leaving the page SHALL stop polling, not the job; returning to the page in the same tab SHALL resume showing its progress. The rest of the app SHALL stay usable during the run.

Known gap, by design: a second tab, or a browser without the stored job id, shows no progress until the person clicks Re-check all, which returns the running job's id and resumes polling. There is no endpoint for finding the active job.

#### Scenario: One at a time with progress

- **GIVEN** open questions on the Unanswered page
- **WHEN** the person starts Re-check all
- **THEN** the request returns a job id at once, the server re-checks the questions one at a time, and the page shows "Re-checking N of M" until the job finishes, then the summary, while the person can keep using the app

#### Scenario: Leaving and returning

- **GIVEN** a running Re-check all
- **WHEN** the person leaves the page and comes back in the same tab
- **THEN** the job kept running and the page shows its current progress

#### Scenario: One run at a time

- **GIVEN** a running Re-check all
- **WHEN** Re-check all is started again, even by two requests at once
- **THEN** no second job is created and both get the running job's id

#### Scenario: A row fails

- **GIVEN** a Re-check all in which one question's re-check fails
- **WHEN** the job finishes
- **THEN** the other questions were still re-checked, the summary counts one failed, and that row shows its error state
