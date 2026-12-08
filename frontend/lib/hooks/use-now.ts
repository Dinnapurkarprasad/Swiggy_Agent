"use client";

import { useEffect, useState } from "react";

// The current time, refreshed every `ms`. For "running for 12s" style labels.
export function useNow(ms = 1000): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), ms);
    return () => clearInterval(timer);
  }, [ms]);
  return now;
}
