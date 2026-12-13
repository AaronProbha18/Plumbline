"use client"

import { Tooltip as TooltipPrimitive } from "@base-ui/react/tooltip"
import { type ReactElement, useState } from "react"
import { cn } from "@/lib/utils"

/** The one provider, at the app root: a 500 ms delay on the first hover, then no delay to a neighbouring trigger (Base UI's group, `timeout` 400 ms by default). */
function TooltipProvider({
  delay = 500,
  ...props
}: TooltipPrimitive.Provider.Props) {
  return (
    <TooltipPrimitive.Provider
      data-slot="tooltip-provider"
      delay={delay}
      {...props}
    />
  )
}

function Tooltip({ ...props }: TooltipPrimitive.Root.Props) {
  return <TooltipPrimitive.Root data-slot="tooltip" {...props} />
}

function TooltipTrigger({ ...props }: TooltipPrimitive.Trigger.Props) {
  return <TooltipPrimitive.Trigger data-slot="tooltip-trigger" {...props} />
}

function TooltipContent({
  className,
  side = "top",
  sideOffset = 4,
  align = "center",
  alignOffset = 0,
  children,
  ...props
}: TooltipPrimitive.Popup.Props &
  Pick<
    TooltipPrimitive.Positioner.Props,
    "align" | "alignOffset" | "side" | "sideOffset"
  >) {
  return (
    <TooltipPrimitive.Portal>
      <TooltipPrimitive.Positioner
        align={align}
        alignOffset={alignOffset}
        side={side}
        sideOffset={sideOffset}
        className="isolate z-50"
      >
        <TooltipPrimitive.Popup
          data-slot="tooltip-content"
          className={cn(
            "z-50 inline-flex w-fit max-w-65 origin-(--transform-origin) items-center gap-1.5 rounded-md bg-tooltip px-2.5 py-1.5 text-small text-tooltip-foreground has-data-[slot=kbd]:pr-1.5 data-[side=bottom]:slide-in-from-top-2 data-[side=inline-end]:slide-in-from-left-2 data-[side=inline-start]:slide-in-from-right-2 data-[side=left]:slide-in-from-right-2 data-[side=right]:slide-in-from-left-2 data-[side=top]:slide-in-from-bottom-2 **:data-[slot=kbd]:relative **:data-[slot=kbd]:isolate **:data-[slot=kbd]:z-50 **:data-[slot=kbd]:rounded-sm data-[state=delayed-open]:animate-in data-[state=delayed-open]:fade-in-0 data-[state=delayed-open]:zoom-in-95 data-open:animate-in data-open:fade-in-0 data-open:zoom-in-95 data-closed:animate-out data-closed:fade-out-0 data-closed:zoom-out-95",
            className
          )}
          {...props}
        >
          <span className="line-clamp-2 break-words">{children}</span>
          <TooltipPrimitive.Arrow className="z-50 size-2.5 translate-y-[calc(-50%-2px)] rotate-45 rounded-[2px] bg-tooltip fill-tooltip data-[side=bottom]:top-1 data-[side=inline-end]:top-1/2! data-[side=inline-end]:-left-1 data-[side=inline-end]:-translate-y-1/2 data-[side=inline-start]:top-1/2! data-[side=inline-start]:-right-1 data-[side=inline-start]:-translate-y-1/2 data-[side=left]:top-1/2! data-[side=left]:-right-1 data-[side=left]:-translate-y-1/2 data-[side=right]:top-1/2! data-[side=right]:-left-1 data-[side=right]:-translate-y-1/2 data-[side=top]:-bottom-2.5" />
        </TooltipPrimitive.Popup>
      </TooltipPrimitive.Positioner>
    </TooltipPrimitive.Portal>
  )
}

/** A tooltip on `children`, one element, only while `show`. For an icon-only button, `label` is the same words as its `aria-label`. */
function WithTooltip({
  label,
  side,
  show = true,
  children,
}: {
  label: string
  side?: "top" | "bottom" | "left" | "right"
  show?: boolean
  children: ReactElement
}) {
  if (!show) return children
  return (
    <Tooltip>
      <TooltipTrigger render={children} />
      <TooltipContent side={side}>{label}</TooltipContent>
    </Tooltip>
  )
}

/** Whether `trigger`, or an element inside it, is clipped (`truncate` or `line-clamp-*`: overflow hidden) and its content does not fit. */
const isCutOff = (trigger: Element | null) =>
  !!trigger &&
  [trigger, ...trigger.querySelectorAll("*")].some(
    (el) =>
      el instanceof HTMLElement &&
      getComputedStyle(el).overflow !== "visible" &&
      (el.scrollWidth > el.clientWidth || el.scrollHeight > el.clientHeight)
  )

/**
 * A tooltip with the full `label` on `children` (one element), shown only while it is cut off. It is measured when the tooltip
 * would open, so a resize needs no observer. Put it on the focusable element so the keyboard gets it too.
 */
function CutOffTooltip({
  label,
  side,
  children,
}: {
  label: string
  side?: "top" | "bottom" | "left" | "right"
  children: ReactElement
}) {
  const [open, setOpen] = useState(false)
  return (
    <Tooltip
      open={open}
      onOpenChange={(next, { trigger }) => setOpen(next && isCutOff(trigger ?? null))}
    >
      <TooltipTrigger render={children} />
      <TooltipContent side={side}>{label}</TooltipContent>
    </Tooltip>
  )
}

/**
 * `children` (one button) with the `reason` it is disabled, if it is. A disabled button gets no hover or focus, so while there
 * is a reason the tooltip sits on a focusable wrapper around it; the button's `disabled:pointer-events-none` lets the pointer through.
 */
function DisabledReason({ reason, children }: { reason?: string; children: ReactElement }) {
  if (!reason) return children
  return (
    <Tooltip>
      <TooltipTrigger render={<span role="group" aria-label={reason} tabIndex={0} className="inline-flex rounded-lg outline-none focus-visible:ring-3 focus-visible:ring-ring" />}>
        {children}
      </TooltipTrigger>
      <TooltipContent>{reason}</TooltipContent>
    </Tooltip>
  )
}

export { Tooltip, TooltipTrigger, TooltipContent, TooltipProvider, WithTooltip, CutOffTooltip, DisabledReason }
