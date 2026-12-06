import { forwardRef } from "react";
import { cn } from "@/lib/utils";

const BASE =
  "inline-flex h-control min-h-control items-center justify-center gap-2 whitespace-nowrap rounded-pill px-6 text-small font-medium " +
  "transition-[transform,box-shadow,background-color,color] duration-150 motion-reduce:transform-none " +
  "disabled:pointer-events-none disabled:opacity-50";

const VARIANTS = {
  primary: "bg-ink text-white hover:-translate-y-px hover:shadow-card",
  secondary: "border border-ink bg-white text-ink hover:-translate-y-px hover:shadow-card",
  outline: "border border-lime bg-transparent text-white hover:bg-lime-hover hover:text-ink",
};

export const PillButton = forwardRef(function PillButton(
  { as: Component = "button", variant = "primary", className, ...props },
  ref,
) {
  const extra = Component === "button" && !props.type ? { type: "button" } : {};
  return <Component ref={ref} className={cn(BASE, VARIANTS[variant], className)} {...extra} {...props} />;
});
