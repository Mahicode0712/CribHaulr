"use client";

import React from "react";
import { motion, HTMLMotionProps } from "framer-motion";
import { cn } from "@/lib/utils";

export interface StickerProps extends Omit<HTMLMotionProps<"div">, "children"> {
  children?: React.ReactNode;
  tilt?: "left" | "right" | "none";
  color?: "yellow" | "pink" | "cyan" | "green" | "vibe";
}

export function Sticker({
  className,
  tilt = "left",
  color = "vibe",
  children,
  ...props
}: StickerProps) {
  const tiltClasses = {
    left: "rotate-0",
    right: "rotate-0",
    none: "rotate-0",
  };

  const colorStyles = {
    vibe: "bg-accent text-on-accent",
    yellow: "bg-accent text-on-accent",
    pink: "bg-accent text-on-accent",
    cyan: "bg-accent text-on-accent",
    green: "bg-accent text-on-accent",
  };

  return (
    <motion.div
      whileHover={{ y: -1 }}
      whileTap={{ scale: 0.98 }}
      transition={{ type: "spring", stiffness: 400, damping: 20 }}
      className={cn(
        "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-[var(--hairline)] text-xs font-semibold select-none cursor-default shadow-[var(--shadow-sm)] transition-transform duration-150",
        tiltClasses[tilt],
        colorStyles[color],
        className
      )}
      {...props}
    >
      {children}
    </motion.div>
  );
}
