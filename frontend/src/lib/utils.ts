import { createCn } from "cn/config"

// The --text-* type scale (index.css). Without these names the merge reads `text-small` as a colour and drops a real colour class beside it.
export const cn = createCn({
  extend: { classGroups: { "font-size": [{ text: ["display", "title", "heading", "lead", "body", "small", "caption"] }] } },
})
