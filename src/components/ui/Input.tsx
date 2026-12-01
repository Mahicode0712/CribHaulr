"use client";

import React, { forwardRef } from "react";
import { cn } from "@/lib/utils";

export type InputProps = React.InputHTMLAttributes<HTMLInputElement>;

export const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "h-11 w-full rounded-[var(--radius-md)] border border-[var(--hairline)] bg-surface px-3.5 text-sm text-ink shadow-[var(--shadow-sm)] outline-none transition-[border-color,box-shadow] placeholder:text-muted focus:border-[var(--hairline-strong)] focus:ring-3 focus:ring-[var(--ring)]",
        className
      )}
      {...props}
    />
  )
);

Input.displayName = "Input";
