import { useCallback, useEffect, useRef, useState } from 'react'
import { getJob, startRecheckAll, type Job, type Range } from './api'

/** The running job's id, kept for this tab only so coming back to the page resumes its progress. */
export const JOB_KEY = 'plumbline.recheckAllJob'
const POLL_MS = 1000

const finished = (job: Job) => job.state === 'succeeded' || job.state === 'failed'

/**
 * Re-check all as a server job: `start` submits it (or joins the running one) and polls every second until
 * it finishes; `onFinish` gets the final job. Leaving the page stops polling, not the job; a stored id is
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
    const poll = async () => {
      try {
        const next = await getJob(jobId)
        if (stopped) return
        setJob(next)
        if (finished(next)) {
          sessionStorage.removeItem(JOB_KEY)
          setJobId(null)
          latestOnFinish.current(next)
          return
        }
      } catch {
        if (stopped) return
        sessionStorage.removeItem(JOB_KEY)
        setJobId(null)
        setLost(true)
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
