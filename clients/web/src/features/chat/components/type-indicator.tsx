import React, { type CSSProperties, useInsertionEffect } from "react";

export interface TypingBubbleProps {
    /** Show / hide the indicator. When it becomes true, the entrance animation replays. Default: true */
    visible?: boolean;
    /** Dot diameter in px. Default: 10 */
    size?: number;
    /** Dot color. Pass an array to color each dot individually (it repeats if shorter than dotCount). Default: "#00D4FF" */
    color?: string | string[];
    /** Number of dots. Default: 3 */
    dotCount?: number;
    /** Space between dots as a multiple of `size`. Default: 0.6 */
    gap?: number;
    /** "bounce" = dots jump up; "pulse" = dots fade/grow in place (Discord-style). Default: "bounce" */
    motion?: "bounce" | "pulse";
    /** How high each dot jumps, as a multiple of `size` (bounce only). Default: 0.8 */
    bounceHeight?: number;
    /** Duration of one full dot cycle in ms. Default: 1200 */
    speed?: number;
    /** Fade the dots in one by one when they first appear. Default: true */
    animateIn?: boolean;

    /** Pill background behind the dots (any CSS color/gradient). Omit for no pill. */
    background?: string;
    /** Sweep a shimmer highlight across the pill. Adds a default pill if `background` is omitted. Default: false */
    shimmer?: boolean;
    /** Shimmer highlight color. Default: "rgba(255,255,255,0.6)" */
    shimmerColor?: string;
    /** Duration of one shimmer sweep in ms. Default: 1600 */
    shimmerSpeed?: number;
    /** Class / inline styles for the dots pill itself (border, ring, padding…). */
    dotsClassName?: string;
    dotsStyle?: CSSProperties;

    /** Text shown next to the dots, e.g. "Alex is typing". Also read by screen readers.
     *  If omitted, nothing is shown and screen readers hear "Typing…". */
    label?: React.ReactNode;
    /** Which side of the dots the label sits on. Default: "right" */
    labelPosition?: "left" | "right";
    /** Space between label and dots (any CSS length). Default: "0.5em" */
    labelGap?: string;
    /** Class / inline styles for the label text (font, color, size…). */
    labelClassName?: string;
    labelStyle?: CSSProperties;

    /** Class / inline styles for the outer wrapper (positioning etc.). */
    className?: string;
    style?: CSSProperties;
}

const STYLE_ID = "typing-bubble-styles-v2";

/*
 * Wrapped in `@layer base` so these defaults have LOW priority:
 * any class you pass (Tailwind v3 or v4, CSS modules, plain CSS) overrides them.
 */
const css = `
@layer base {
.tb-root{display:inline-flex;align-items:center;gap:var(--tb-label-gap);width:fit-content;max-width:100%;}
.tb-root.tb-label-left{flex-direction:row-reverse;}
.tb-dots{--tb-motion:tb-bounce;display:inline-flex;align-items:flex-end;gap:calc(var(--tb-size) * var(--tb-gap));
  padding-top:calc(var(--tb-size) * var(--tb-bounce));line-height:0;}
.tb-pulse .tb-dots{--tb-motion:tb-pulse-dot;align-items:center;padding-top:0;}
.tb-dots.tb-pill{position:relative;isolation:isolate;overflow:hidden;border-radius:9999px;background:var(--tb-pill-bg);
  padding:calc(var(--tb-size) * (0.9 + var(--tb-bounce))) calc(var(--tb-size) * 1.3) calc(var(--tb-size) * 0.9);}
.tb-pulse .tb-dots.tb-pill{padding:calc(var(--tb-size) * 0.9) calc(var(--tb-size) * 1.3);}
.tb-pill.tb-shimmer::before{content:"";position:absolute;inset:0;z-index:-1;
  background:linear-gradient(100deg,transparent 20%,var(--tb-shimmer-color) 50%,transparent 80%);
  transform:translateX(-100%);animation:tb-shimmer var(--tb-shimmer-speed) ease-in-out infinite;}
.tb-dot{width:var(--tb-size);height:var(--tb-size);border-radius:50%;background:var(--tb-color);flex-shrink:0;
  animation:var(--tb-motion) var(--tb-speed) ease-in-out infinite;animation-delay:var(--tb-delay);}
.tb-enter .tb-dot{opacity:0;animation:tb-in 300ms cubic-bezier(.34,1.56,.64,1) forwards,
  var(--tb-motion) var(--tb-speed) ease-in-out infinite;
  animation-delay:var(--tb-in-delay),calc(300ms + var(--tb-delay));}
.tb-label{line-height:1.2;}
.tb-sr{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
@media (prefers-reduced-motion:reduce){
  .tb-pill.tb-shimmer::before{animation:none;opacity:0}
  .tb-dot,.tb-enter .tb-dot{opacity:1;animation:tb-fade calc(var(--tb-speed) * 1.5) ease-in-out infinite;
    animation-delay:var(--tb-delay)}
}
}
@keyframes tb-in{from{opacity:0;transform:scale(0)}to{opacity:1;transform:scale(1)}}
@keyframes tb-bounce{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(calc(var(--tb-size) * var(--tb-bounce) * -1))}}
@keyframes tb-pulse-dot{0%,60%,100%{opacity:.35;transform:scale(.75)}30%{opacity:1;transform:scale(1)}}
@keyframes tb-shimmer{to{transform:translateX(100%)}}
@keyframes tb-fade{0%,100%{opacity:.4}50%{opacity:1}}`;

/** Injects the stylesheet once per document. */
function useInjectStyles() {
    useInsertionEffect(() => {
        if (document.getElementById(STYLE_ID)) return;
        const el = document.createElement("style");
        el.id = STYLE_ID;
        el.textContent = css;
        document.head.appendChild(el);
    }, []);
}

const cx = (...c: Array<string | false | undefined>) =>
    c.filter(Boolean).join(" ");

export const TypingBubble: React.FC<TypingBubbleProps> = ({
    visible = true,
    size = 10,
    color = "#00D4FF",
    dotCount = 3,
    gap = 0.6,
    motion = "bounce",
    bounceHeight = 0.8,
    speed = 1200,
    animateIn = true,
    background,
    shimmer = false,
    shimmerColor = "rgba(255,255,255,0.6)",
    shimmerSpeed = 1600,
    dotsClassName,
    dotsStyle,
    label,
    labelPosition = "right",
    labelGap = "0.5em",
    labelClassName,
    labelStyle,
    className,
    style,
}) => {
    useInjectStyles();
    if (!visible) return null;

    const count = Math.max(1, Math.floor(dotCount));
    const colors = Array.isArray(color) ? color : [color];
    // Spread the dots across ~40% of the cycle so they ripple left to right.
    const stagger = (speed * 0.4) / Math.max(1, count - 1);
    const pillBg = background ?? (shimmer ? "rgba(142,142,147,0.18)" : undefined);
    const hasLabel = label != null && label !== "";

    const vars = {
        "--tb-size": `${size}px`,
        "--tb-gap": gap,
        "--tb-bounce": motion === "bounce" ? bounceHeight : 0,
        "--tb-speed": `${speed}ms`,
        "--tb-label-gap": labelGap,
        "--tb-pill-bg": pillBg,
        "--tb-shimmer-color": shimmerColor,
        "--tb-shimmer-speed": `${shimmerSpeed}ms`,
    } as CSSProperties;

    return (
        <span
            role="status"
            aria-live="polite"
            className={cx(
                "tb-root",
                animateIn && "tb-enter",
                motion === "pulse" && "tb-pulse",
                labelPosition === "left" && "tb-label-left",
                className,
            )}
            style={{ ...vars, ...style }}
        >
            <span
                aria-hidden="true"
                className={cx(
                    "tb-dots",
                    pillBg && "tb-pill",
                    pillBg && shimmer && "tb-shimmer",
                    dotsClassName,
                )}
                style={dotsStyle}
            >
                {Array.from({ length: count }, (_, i) => (
                    <span
                        key={i}
                        className="tb-dot"
                        style={
                            {
                                "--tb-color": colors[i % colors.length],
                                "--tb-delay": `${i * stagger}ms`,
                                "--tb-in-delay": `${i * 90}ms`,
                            } as CSSProperties
                        }
                    />
                ))}
            </span>
            {hasLabel ? (
                <span className={cx("tb-label", labelClassName)} style={labelStyle}>
                    {label}
                </span>
            ) : (
                <span className="tb-sr">Typing…</span>
            )}
        </span>
    );
};

export default TypingBubble;
