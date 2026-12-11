import React from "react";
import { Button } from "design/components/ui/button";
import { InputOTP, InputOTPGroup, InputOTPSeparator, InputOTPSlot } from "design/components/ui/input-otp";
import { Spinner } from "design/components/ui/spinner";
import { useCountdown, formatSeconds } from "@/shared/hooks/use-countdown";
import type { AppError } from "@/settings/app/error";
import type { ApiErrorBody } from "../../types";

export const CODE_LENGTH = 6;

export type OtpVerificationProps = {
  /** Sent when the code is complete or Confirm is pressed. */
  onVerify: (code: string) => void;
  /** Leave out when this flow cannot resend. */
  onResend?: () => void;
  verifying: boolean;
  resending?: boolean;
  /** The last verify/resend error, shown under the input. */
  error?: AppError<ApiErrorBody> | Error | null;
  /** Epoch ms when Resend becomes available. */
  resendAt?: number | null;
  /** Epoch ms when the code stops working, if known. */
  expiresAt?: number | null;
  resendsLeft?: number | null;
  /** Shown above the input, e.g. "We sent a code to a***@mail.com". */
  description?: React.ReactNode;
  submitLabel?: string;
  length?: number;
};

export function errorMessage(error: OtpVerificationProps["error"]): string | null {
  if (!error) return null;
  const body = (error as AppError<ApiErrorBody>).response?.data;
  return body?.errors?.[0]?.message ?? error.message ?? "Something went wrong. Please try again.";
}

/**
 * The one code entry used everywhere: signup email verification, password
 * reset, sign in by code and adding an email in settings.
 *
 * Owns only the input and the timers. The page decides what verifying and
 * resending mean, so the same component serves auth and account flows.
 */
export function OtpVerification({
  onVerify,
  onResend,
  verifying,
  resending = false,
  error,
  resendAt,
  expiresAt,
  resendsLeft,
  description,
  submitLabel = "Confirm",
  length = CODE_LENGTH,
}: OtpVerificationProps) {
  const [code, setCode] = React.useState("");
  const resendIn = useCountdown(resendAt);
  const expiresIn = useCountdown(expiresAt);
  const expired = Boolean(expiresAt) && expiresIn === 0;
  const message = errorMessage(error);
  const half = Math.ceil(length / 2);

  // A failed attempt clears the input so the next code can be typed fresh.
  React.useEffect(() => {
    if (error) setCode("");
  }, [error]);

  const submit = (value: string) => {
    if (value.length === length && !verifying) onVerify(value);
  };

  return (
    <form
      className="flex flex-col gap-4 w-full"
      onSubmit={(e) => {
        e.preventDefault();
        submit(code);
      }}
    >
      {description && <p className="text-sm text-muted-foreground text-center">{description}</p>}

      <div className="w-fit mx-auto">
        <InputOTP
          maxLength={length}
          value={code}
          onChange={setCode}
          onComplete={submit}
          pattern="^[0-9]+$"
          inputMode="numeric"
          autoComplete="one-time-code"
          autoFocus
          disabled={verifying || expired}
        >
          <InputOTPGroup>
            {Array.from({ length: half }, (_, i) => (
              <InputOTPSlot key={i} index={i} className="w-12 h-10" aria-invalid={Boolean(message)} />
            ))}
          </InputOTPGroup>
          <InputOTPSeparator />
          <InputOTPGroup>
            {Array.from({ length: length - half }, (_, i) => (
              <InputOTPSlot key={i} index={half + i} className="w-12 h-10" aria-invalid={Boolean(message)} />
            ))}
          </InputOTPGroup>
        </InputOTP>
      </div>

      {message && <p role="alert" className="text-destructive text-sm text-center">{message}</p>}

      {expiresAt && (
        <p className={`text-xs text-center ${expired ? "text-destructive" : "text-muted-foreground"}`}>
          {expired ? "This code has expired. Send a new one." : `Code expires in ${formatSeconds(expiresIn)}`}
        </p>
      )}

      <Button
        type="submit"
        variant="glass"
        size="lg"
        className="w-full rounded-full"
        disabled={verifying || expired || code.length !== length}
      >
        {verifying ? (
          <span className="flex items-center gap-2">
            <Spinner /> Verifying...
          </span>
        ) : (
          submitLabel
        )}
      </Button>

      {onResend && (
        <div className="flex flex-col items-center gap-1 text-sm">
          {resendIn > 0 && !expired ? (
            <span className="text-muted-foreground">You can resend the code in {formatSeconds(resendIn)}</span>
          ) : resendsLeft === 0 ? (
            <span className="text-muted-foreground">No resends left. Start again to get a new code.</span>
          ) : (
            <Button type="button" variant="ghost" className="rounded-full" disabled={resending} onClick={onResend}>
              {resending ? (
                <span className="flex items-center gap-2">
                  <Spinner /> Sending...
                </span>
              ) : (
                "Resend code"
              )}
            </Button>
          )}
          {typeof resendsLeft === "number" && resendsLeft > 0 && (
            <span className="text-xs text-muted-foreground">{resendsLeft} resend(s) left</span>
          )}
        </div>
      )}
    </form>
  );
}

export default OtpVerification;
