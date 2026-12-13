import { MoonIcon, SunIcon } from 'lucide-react'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useTheme } from './theme'

/**
 * The light/dark switch at the right of every page header. The knob (26px) sits on the current theme in a 60x34 pill.
 * The tooltip describes the action; the switch keeps its own accessible name.
 */
export function ThemeToggle() {
  const [theme, toggle] = useTheme()
  const dark = theme === 'dark'
  const icon = 'absolute top-1/2 size-3.5 -translate-y-1/2'
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <button
            type="button"
            role="switch"
            aria-label="Dark theme"
            aria-checked={dark}
            onClick={toggle}
            className="relative h-8.5 w-15 shrink-0 rounded-full border border-input bg-muted outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          >
            <span
              aria-hidden="true"
              className={`absolute top-[3px] left-[3px] size-6.5 rounded-full bg-primary transition-transform duration-150 motion-reduce:transition-none ${dark ? 'translate-x-[26px]' : ''}`}
            />
            <SunIcon aria-hidden="true" className={`${icon} left-[9px] ${dark ? 'text-muted-foreground' : 'text-primary-foreground'}`} />
            <MoonIcon aria-hidden="true" className={`${icon} right-[9px] ${dark ? 'text-primary-foreground' : 'text-muted-foreground'}`} />
          </button>
        }
      />
      <TooltipContent side="bottom">{dark ? 'Switch to light theme' : 'Switch to dark theme'}</TooltipContent>
    </Tooltip>
  )
}
