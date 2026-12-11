import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, getJob, startRecheckAll, type Job, type Range } from './api'

/** The running job's id, kept for this tab only so coming back to the page resumes its progress. */
export const JOB_KEY = 'plumbline.recheckAllJob'
const POLL_MS = 1000
const MAX_FAILURES = 4 // consecutive poll failures before giving up; a 404 (the row is gone) drops the stored id with no error

const finished = (job: Job) => job.state === 'succeeded' || job.state === 'failed'

/**
 * Re-check all as a server job: `start` submits it (or joins the running one) and polls every second until
 * it finishes; a poll that fails is retried after 1 s, 2 s, then 4 s, and the run stops on the fourth failure in a
 * row; a 404 means the row is gone, so the stored id is dropped quietly; `onFinish` gets the final job. Leaving the page stops polling, not the job; a stored id is
 * resumed on mount. `lost` is set when starting or polling failed, so the page can say the run stopped.
 */
export function useRecheckAllJob(onFinish: (job: Job) => void) {
  const [jobId, setJobId] = useState<string | null>(() => (typeof sessionStorage === 'undefined' ? null : sessionStorage.getItem(JOB_KEY))) // no storage in a server render
  const [job, setJob] = useState<Job | null>(null)
  const [starting, setStarting] = useState(false)
  const [lost, setLost] = useState(false)
  const latestOnFinish = useRef(onFinish)
  useEffect(() => {
    latestOnFinish.current = onFinish
  })

  useEffect(() => {
    if (!jobId) return
    let stopped = false
    let timer: ReturnType<typeof setTimeout>
    let failures = 0
    const forget = () => {
      sessionStorage.removeItem(JOB_KEY)
      setJobId(null)
    }
    const poll = async () => {
      try {
        const next = await getJob(jobId)
        if (stopped) return
        failures = 0
        setJob(next)
        if (finished(next)) {
          forget()
          latestOnFinish.current(next)
          return
        }
      } catch (error) {
        if (stopped) return
        if (error instanceof ApiError && error.status === 404) {
          forget() // the row is gone (pruned, or deleted by Delete everything): nothing to report
          return
        }
        failures += 1
        if (failures >= MAX_FAILURES) {
          forget()
          setLost(true)
          return
        }
        timer = setTimeout(poll, POLL_MS * 2 ** (failures - 1)) // 1 s, 2 s, then 4 s
        return
      }
      timer = setTimeout(poll, POLL_MS)
    }
    poll()
    return () => {
      stopped = true
      clearTimeout(timer)
    }
  }, [jobId])

  const start = useCallback(async (days: Range) => {
    setStarting(true)
    setLost(false)
    setJob(null)
    try {
      const id = await startRecheckAll(days)
      sessionStorage.setItem(JOB_KEY, id)
      setJobId(id)
    } catch {
      setLost(true)
    } finally {
      setStarting(false)
    }
  }, [])

  return { job, running: starting || jobId !== null, lost, start }
}
