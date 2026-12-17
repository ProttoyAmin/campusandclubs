/**
 * /config/settings/joining/: everything about getting into (and out of) the
 * club, on one page and saved together (PATCH settings/joining/):
 *
 *   Visibility     who can see the club (privacy)
 *   Who can join   everyone, or people from the club's institute (scope)
 *   Access         instant, by application or by invite (limited by privacy)
 *   Applications   decision, interviews, re-applying; shown with "application"
 *   Leaving        members ask to leave and reviewers decide
 *
 * Access, interviews and leaving also switch the Applications, Interviews and
 * Leave requests modules; they aren't switched on the Modules page.
 */
import React from "react";
import { Link } from "react-router-dom";
import { toast } from "design/components/ui/toast";
import { RadioGroup, RadioGroupItem } from "design/components/ui/radio-group";
import { Switch } from "design/components/ui/switch";
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldGroup,
    FieldLabel,
    FieldTitle,
} from "design/components/ui/field";
import { ALLOWED_ACCESS_BY_PRIVACY, AccessOptions, PrivacyOptions, ScopeOptions } from "validation/club";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubJoining } from "@/features/club/hooks/admin.hooks";
import { useUpdateJoiningMutation } from "@/features/club/mutations";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import SettingsSaveBar, { apiErrorMessage, useDraft } from "@/features/club/components/forms/settings-save-bar";
import type { ClubJoining, ClubJoiningUpdate } from "@/features/club/types/admin";
import { paths } from "@/settings/routes";

type Draft = Pick<
    ClubJoining,
    | "privacy"
    | "scope"
    | "access"
    | "application_decision"
    | "allow_reapplication"
    | "requires_interview"
    | "leave_application"
>;

const PRIVACY: Record<Draft["privacy"], { label: string; help: string }> = {
    public: { label: "Public", help: "Anyone can find the club and see what it posts." },
    private: { label: "Private", help: "Anyone can find the club; only members see inside." },
    secret: { label: "Secret", help: "Hidden from search. People join by invite only." },
};

const SCOPE: Record<Draft["scope"], { label: string; help: string }> = {
    open: { label: "Everyone", help: "Anyone can join, from any institute or none." },
    exclusive: { label: "The club's institute", help: "Only people verified with the club's institute." },
    intra: { label: "Any institute", help: "Anyone verified with an institute." },
};

const ACCESS: Record<Draft["access"], { label: string; help: string }> = {
    instant: { label: "Instant", help: "People join with one tap." },
    application: { label: "By application", help: "People apply and reviewers decide." },
    invite_only: { label: "Invite only", help: "People join with an invite from a member." },
};

const ToggleRow = ({
    id,
    title,
    help,
    checked,
    onChange,
}: {
    id: string;
    title: string;
    help: string;
    checked: boolean;
    onChange: (on: boolean) => void;
}) => (
    <FieldGroup className="w-full border rounded-md">
        <Field orientation="horizontal">
            <FieldLabel htmlFor={id} className="p-3 rounded-md">
                <FieldContent>
                    <FieldTitle>{title}</FieldTitle>
                    <FieldDescription className="text-sm text-muted-foreground">{help}</FieldDescription>
                </FieldContent>
                <Switch id={id} checked={checked} onCheckedChange={onChange} />
            </FieldLabel>
        </Field>
    </FieldGroup>
);

function Choices<T extends string>({
    name,
    options,
    labels,
    value,
    onChange,
    isAllowed = () => true,
}: {
    name: string;
    options: readonly T[];
    labels: Record<T, { label: string; help: string }>;
    value: T;
    onChange: (next: T) => void;
    isAllowed?: (option: T) => boolean;
}) {
    return (
        <RadioGroup value={value} onValueChange={(next) => onChange(next as T)} aria-label={name}>
            {options.map((option) => {
                const allowed = isAllowed(option);
                return (
                    <FieldLabel key={option} htmlFor={`${name}-${option}`}>
                        <Field orientation="horizontal" className={`rounded-xl ${allowed ? "" : "opacity-50"}`}>
                            <FieldContent>
                                <FieldTitle>{labels[option].label}</FieldTitle>
                                <FieldDescription>{labels[option].help}</FieldDescription>
                            </FieldContent>
                            <RadioGroupItem value={option} id={`${name}-${option}`} disabled={!allowed} />
                        </Field>
                    </FieldLabel>
                );
            })}
        </RadioGroup>
    );
}

const Section = ({ title, help, children }: { title: string; help?: React.ReactNode; children: React.ReactNode }) => (
    <section className="w-full space-y-3">
        <div className="space-y-1 flex items-center justify-between">
            <h3 className="text-xl font-semibold">{title}</h3>
            {help && <p className="text-sm text-muted-foreground">{help}</p>}
        </div>
        {children}
    </section>
);

const ClubJoiningSettings = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const { data, isLoading } = useClubJoining(clubId);
    const update = useUpdateJoiningMutation(clubId, clubSlug);

    const saved = React.useMemo<Draft | undefined>(
        () =>
            data && {
                privacy: data.privacy,
                scope: data.scope,
                access: data.access,
                application_decision: data.application_decision,
                allow_reapplication: data.allow_reapplication,
                requires_interview: data.requires_interview,
                leave_application: data.leave_application,
            },
        [data],
    );
    const draft = useDraft<Draft>(saved);
    const guard = useUnsavedChanges({ isDirty: draft.isDirty });
    const [error, setError] = React.useState<string | null>(null);

    if (isLoading || !data || !saved) return <p>Loading…</p>;

    const values = draft.values;
    const allowedAccess: readonly string[] = ALLOWED_ACCESS_BY_PRIVACY[values.privacy];

    const setPrivacy = (privacy: Draft["privacy"]) => {
        draft.set("privacy", privacy);
        // Keep access valid: switch to the first one this privacy allows.
        const allowed: readonly string[] = ALLOWED_ACCESS_BY_PRIVACY[privacy];
        if (!allowed.includes(values.access)) draft.set("access", allowed[0] as Draft["access"]);
    };

    const leavingApplications = saved.access === "application" && values.access !== "application";
    const skipsInterview = values.application_decision === "auto_accept" && values.requires_interview;

    const handleSave = () => {
        setError(null);
        update.mutate(draft.changes as ClubJoiningUpdate, {
            onSuccess: () => {
                toast.add({ title: "Joining settings updated", type: "success" });
                guard.proceed();
            },
            onError: (e) => setError(apiErrorMessage(e)),
        });
    };

    return (
        <div className="relative min-h-full pb-24 md:p-4 space-y-12">
            <Section title="Visibility" help="Who can find the club and see inside it.">
                <Choices name="privacy" options={PrivacyOptions} labels={PRIVACY} value={values.privacy} onChange={setPrivacy} />
            </Section>

            <Section
                title="Who can join"
                help={data.can_limit_scope
                    ? "Limit joining to people verified with an institute."
                    : "This club has no institute, so it's open to everyone."}
            >
                <Choices
                    name="scope"
                    options={ScopeOptions}
                    labels={SCOPE}
                    value={values.scope}
                    onChange={(scope) => draft.set("scope", scope)}
                    isAllowed={(scope) => data.can_limit_scope || scope === "open"}
                />
            </Section>

            <Section title="Access" help="How people get in. Members with an invite can always join.">
                <Choices
                    name="access"
                    options={AccessOptions}
                    labels={ACCESS}
                    value={values.access}
                    onChange={(access) => draft.set("access", access)}
                    isAllowed={(access) => allowedAccess.includes(access)}
                />
                {leavingApplications && data.waiting_applications > 0 && (
                    <p role="status" className="text-sm text-muted-foreground">
                        {data.waiting_applications} application{data.waiting_applications === 1 ? " is" : "s are"} still
                        waiting. They stay in Submissions so you can still decide them.
                    </p>
                )}
            </Section>

            {values.access === "application" && (
                <Section
                    title="Applications"
                    help={
                        <>
                            What happens after someone applies.{" "}
                            <Link className="underline" to={paths.private.club.submissions.form(clubSlug)}>
                                Edit the application form
                            </Link>
                        </>
                    }
                >
                    <ToggleRow
                        id="joining-auto-accept"
                        title="Accept automatically"
                        help="Applicants are admitted as soon as they apply, without a review."
                        checked={values.application_decision === "auto_accept"}
                        onChange={(on) => draft.set("application_decision", on ? "auto_accept" : "manual")}
                    />
                    <ToggleRow
                        id="joining-interview"
                        title="Interview applicants"
                        help="Reviewers move an application to interview before they can approve it."
                        checked={values.requires_interview}
                        onChange={(on) => draft.set("requires_interview", on)}
                    />
                    {skipsInterview && (
                        <p role="alert" className="text-sm text-muted-foreground">
                            Accept automatically is on, so applicants are admitted right away and skip the interview.
                        </p>
                    )}
                    <ToggleRow
                        id="joining-reapply"
                        title="Allow re-applying"
                        help="People whose application was rejected can apply again."
                        checked={values.allow_reapplication}
                        onChange={(on) => draft.set("allow_reapplication", on)}
                    />
                </Section>
            )}

            <Section title="Leaving">
                <ToggleRow
                    id="joining-leave-requests"
                    title="Members ask to leave"
                    help="Leaving sends a request that someone with “Review leave requests” approves."
                    checked={values.leave_application}
                    onChange={(on) => draft.set("leave_application", on)}
                />
            </Section>

            <SettingsSaveBar
                label="joining settings"
                isDirty={draft.isDirty}
                isPending={update.isPending}
                error={error}
                guard={guard}
                onSave={handleSave}
                onDiscard={() => {
                    draft.discard();
                    setError(null);
                    guard.proceed();
                }}
            />
        </div>
    );
};

export default ClubJoiningSettings;
