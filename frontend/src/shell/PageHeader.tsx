import type { ReactNode } from 'react'

/** The title bar every content page shares: full-width, bottom border, one `h1`, optional description and right-hand action. */
export function PageHeader({ title, description, action }: { title: string; description?: ReactNode; action?: ReactNode }) {
  return (
    <header className="flex flex-wrap items-center gap-4 border-b border-border px-4 pt-7 pb-5 md:px-10">
      <div className="min-w-60 grow">
        <h1 className="text-[22px] font-semibold tracking-tight">{title}</h1>
        {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
      </div>
      {action}
    </header>
  )
}

/** The padding every content page shares under its header. */
export function PageBody({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`px-4 pt-6 pb-10 md:px-10 ${className}`.trim()}>{children}</div>
}
