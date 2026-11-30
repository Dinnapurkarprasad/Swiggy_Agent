"use client";

import { Link as LinkIcon, Pause, Play } from "lucide-react";
import { motion, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";

import { POP, RISE } from "@/components/landing/motion-presets";
import { PulseDot } from "@/components/landing/pulse-dot";
import {
  AGENT_PHASE,
  AGENT_TAGS,
  LAST_TAG_PHASE,
  MESSAGES,
  PANIC_PHASE,
  RESULT_PHASE,
  STARTS_MS,
  TOTAL_MS,
  phaseDelayMs,
} from "@/components/landing/story-script";
import { Wordmark } from "@/components/landing/wordmark";
import type { StoryMessage, StoryTagTone } from "@/lib/types/landing";
import { cn } from "@/lib/utils";

// Shared animation presets (timings from the design's CSS keyframes).

const TAG_TONE: Record<StoryTagTone, string> = {
  ok: "border-ok text-ok",
  paper: "border-paper text-paper",
  danger: "border-danger text-danger",
  warn: "border-warn text-warn",
};

function formatTime(ms: number): string {
  const seconds = Math.round(ms / 1000);
  return `0:${seconds.toString().padStart(2, "0")}`;
}

export function StoryChat() {
  const [phase, setPhase] = useState(0);
  const [playing, setPlaying] = useState(true);

  // The "video": after each phase's delay, move to the next one; loop after the last.
  useEffect(() => {
    if (!playing) return;
    const timer = setTimeout(
      () => setPhase((p) => (p >= RESULT_PHASE ? 0 : p + 1)),
      phaseDelayMs(phase),
    );
    return () => clearTimeout(timer);
  }, [phase, playing]);

  // Everything on screen is derived from `phase`.
  const agentOn = phase >= AGENT_PHASE;
  const showResult = phase >= RESULT_PHASE;
  const panicking = phase === PANIC_PHASE;
  const visibleMessages = MESSAGES.slice(0, Math.min(phase, MESSAGES.length));
  const visibleTags = agentOn ? AGENT_TAGS.slice(0, Math.max(0, phase - AGENT_PHASE)) : [];
  const typing = phase < PANIC_PHASE || phase === LAST_TAG_PHASE;
  const typingWho =
    phase === LAST_TAG_PHASE ? "dawat. agent" : MESSAGES[Math.min(phase, MESSAGES.length - 1)].who;

  const mood =
    phase === 0
      ? "quiet"
      : phase < PANIC_PHASE
        ? `${phase - 1} requests`
        : panicking
          ? "host panicking"
          : showResult
            ? "plan ready"
            : "agent on it";
  const moodText = panicking
    ? "text-danger"
    : showResult
      ? "text-ok"
      : agentOn
        ? "text-brand"
        : "text-subtle";
  const moodDot = panicking ? "bg-danger" : showResult ? "bg-ok" : agentOn ? "bg-brand" : "bg-subtle";

  // Progress bar: while playing, animate to the end of the current phase over its delay.
  const progress =
    phase === 0 ? 0 : ((playing ? STARTS_MS[phase + 1] : STARTS_MS[phase]) / TOTAL_MS) * 100;
  const progressSeconds = phase === 0 || !playing ? 0 : phaseDelayMs(phase) / 1000;

  return (
    <div
      role="region"
      aria-label="Story: from group chat to party plan"
      className={cn(
        // Mobile: fixed height. Desktop: shrink to fit the screen under the nav (400–560px),
        // so the whole hero is visible without scrolling.
        "relative flex h-[520px] w-full flex-col overflow-hidden rounded-[20px] border bg-panel transition-colors duration-[600ms] lg:h-[clamp(400px,calc(100svh-150px),560px)]",
        agentOn ? "border-brand" : "border-line",
      )}
    >
      {showResult && (
        <motion.div
          aria-hidden
          className="absolute inset-x-0 top-0 z-[2] h-0.5 origin-left bg-brand"
          initial={{ scaleX: 0 }}
          animate={{ scaleX: 1 }}
          transition={{ duration: 0.9, ease: [0.7, 0, 0.2, 1] }}
        />
      )}

      {/* Header */}
      <div className="flex flex-none items-center justify-between gap-2.5 border-b border-line px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="grid size-8 flex-none place-items-center rounded-full bg-panel-3 font-heading text-[13px] font-bold">
            SD
          </div>
          <div className="flex min-w-0 flex-col gap-px">
            <span className="text-sm font-semibold">Saturday dinner</span>
            <span className="truncate font-mono text-[10px] text-subtle">
              {agentOn ? "you + 5 friends + dawat. agent" : "you + 5 friends"}
            </span>
          </div>
        </div>
        <span
          className={cn(
            "inline-flex items-center gap-1.5 whitespace-nowrap font-mono text-[10px]",
            moodText,
          )}
        >
          <PulseDot className={cn("size-1.5", moodDot)} />
          {mood}
        </span>
      </div>

      {/* Messages (newest at the bottom) */}
      <div className="flex min-h-0 flex-1 flex-col justify-end gap-2 overflow-hidden p-3.5">
        {visibleMessages.map((message, i) => (
          <ChatMessage key={i} message={message} agentOn={agentOn} />
        ))}

        {agentOn && (
          <>
            <motion.div
              {...RISE}
              className="my-1.5 flex flex-none items-center gap-2.5 font-mono text-[10px] text-brand"
            >
              <span className="h-px flex-1 bg-line" />
              dawat. agent joined
              <span className="h-px flex-1 bg-line" />
            </motion.div>

            <motion.div {...POP} className="flex flex-none flex-col items-start gap-[3px]">
              <span className="text-xs">
                <Wordmark className="tracking-[-0.02em]" />{" "}
                <span className="font-mono text-[10px] text-subtle">agent</span>
              </span>
              <div className="flex max-w-[92%] flex-col gap-2 rounded-[14px] border border-brand bg-panel-2 px-3 py-2.5">
                <span className="text-[13.5px] leading-[1.45]">
                  <span className="font-semibold text-brand">Relax, host.</span> I&apos;ve read
                  the whole chat.
                </span>
                {visibleTags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {visibleTags.map((t) => (
                      <motion.span
                        key={t.tag}
                        {...POP}
                        className={cn(
                          "inline-flex items-center rounded-md border px-[7px] py-1 font-mono text-[10.5px]",
                          TAG_TONE[t.tone],
                        )}
                      >
                        {t.tag}
                      </motion.span>
                    ))}
                  </div>
                )}
              </div>
            </motion.div>
          </>
        )}

        {showResult && <PlanCard />}

        {typing && <TypingIndicator who={typingWho} />}
      </div>

      {/* Video controls */}
      <div className="flex flex-none items-center gap-2.5 border-t border-line bg-[#131311] py-1.5 pl-1.5 pr-3">
        <button
          type="button"
          onClick={() => setPlaying((p) => !p)}
          aria-label={playing ? "Pause" : "Play"}
          className="grid size-11 flex-none place-items-center rounded-[10px] text-paper hover:bg-panel-3"
        >
          {playing ? (
            <Pause className="size-4 fill-current" aria-hidden />
          ) : (
            <Play className="size-4 fill-current" aria-hidden />
          )}
        </button>
        <div className="h-1 flex-1 overflow-hidden rounded bg-line">
          <motion.div
            className="h-1 rounded bg-brand"
            initial={false}
            animate={{ width: `${progress}%` }}
            transition={{ duration: progressSeconds, ease: "linear" }}
          />
        </div>
        <span className="flex-none font-mono text-[11px] text-subtle">
          {formatTime(STARTS_MS[phase])} / {formatTime(TOTAL_MS)}
        </span>
      </div>
    </div>
  );
}

function ChatMessage({ message, agentOn }: { message: StoryMessage; agentOn: boolean }) {
  // Once the agent joins, guest messages dim and get "picked up"; the host's panic fades more.
  const pickedUp = agentOn && !message.host;
  const dim = agentOn && message.host && !message.hasLink ? "opacity-45" : pickedUp ? "opacity-55" : "";

  return (
    <motion.div
      initial={POP.initial}
      animate={
        message.panic
          ? { ...POP.animate, x: [0, -6, 6, -4, 4, -2, 0], rotate: [0, -1, 1, 0, 0, 0, 0] }
          : POP.animate
      }
      transition={{
        default: POP.transition,
        // Panic message: shake twice, after it has popped in.
        x: { duration: 0.6, delay: 0.45, repeat: 1, ease: "easeInOut" },
        rotate: { duration: 0.6, delay: 0.45, repeat: 1, ease: "easeInOut" },
      }}
      className={cn(
        "flex flex-none flex-col gap-[3px] transition-opacity duration-[600ms]",
        message.host ? "items-end" : "items-start",
        dim,
      )}
    >
      <span className="font-mono text-[10px] text-subtle">{message.who}</span>
      <div
        className={cn(
          "max-w-[82%] rounded-[14px] border-2 px-3 py-2 text-[13.5px] leading-[1.4]",
          message.host ? "bg-paper text-ink" : "bg-panel-3 text-paper",
          message.panic ? "border-danger" : "border-transparent",
        )}
      >
        {message.text}
        {message.hasLink && (
          <span className="mt-1.5 flex items-center gap-1.5 rounded-lg bg-ink px-2 py-1.5 font-mono text-[11px] text-paper">
            <LinkIcon className="size-3 text-brand" aria-hidden />
            dawat.app/p/saturday
          </span>
        )}
      </div>
      {pickedUp && (
        <motion.span {...RISE} className="font-mono text-[10px] text-brand">
          → picked up by agent
        </motion.span>
      )}
    </motion.div>
  );
}

function PlanCard() {
  return (
    <motion.div
      // Wipes in left → right.
      initial={{ clipPath: "inset(0 100% 0 0)", opacity: 0.4 }}
      animate={{ clipPath: "inset(0 0% 0 0)", opacity: 1 }}
      transition={{ duration: 0.9, ease: [0.7, 0, 0.2, 1] }}
      className="flex w-[92%] flex-none flex-col gap-2 rounded-[14px] bg-paper p-3.5 text-ink"
    >
      <div className="flex items-baseline justify-between gap-2">
        <span className="font-heading text-base font-semibold tracking-[-0.02em]">
          Plan ready · everyone fed
        </span>
        <span className="font-mono text-[10px] text-faint">6.2s</span>
      </div>
      <span className="text-[12.5px] leading-[1.45] text-line-strong">
        <b className="text-ink">South Indian</b> · 2 Jain dosa, idli (dairy-free) · ₹640
      </span>
      <span className="text-[12.5px] leading-[1.45] text-line-strong">
        <b className="text-ink">Biryani</b> · 3 chicken biryani (+1 hungry) · ₹890
      </span>
      <span className="border-t border-[#ddd8cc] pt-2 text-xs font-medium text-ok-light">
        5/5 covered · 0 allergen conflicts
      </span>
    </motion.div>
  );
}

function TypingIndicator({ who }: { who: string }) {
  const reduce = useReducedMotion();
  return (
    <div className="flex flex-none items-center gap-2 font-mono text-[10px] text-faint">
      <span className="inline-flex gap-[3px] rounded-[10px] bg-panel-3 px-[9px] py-[7px]">
        {[0, 0.15, 0.3].map((delay) => (
          <motion.span
            key={delay}
            className="size-[5px] rounded-full bg-subtle"
            animate={reduce ? undefined : { y: [0, -3, 0], opacity: [0.5, 1, 0.5] }}
            transition={{ duration: 1, ease: "easeInOut", repeat: Infinity, delay }}
          />
        ))}
      </span>
      {who} is typing
    </div>
  );
}
