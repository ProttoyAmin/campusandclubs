import React from "react";
import { Input } from "design/components/ui/input";
import { clubCreateSchema } from "validation/club";
import {
  type ClubCreateSchemaType,
  Privacy,
  Access,
  Scope,
  PrivacyOptions,
  ScopeOptions,
  AccessOptions,
  Preset,
  PresetOptions,
} from "validation/club";
import { useForm, Controller } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  Field,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "design/components/ui/field";
import { useComponentId } from "@/shared/hooks/id";
import { Textarea } from "design/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from "design/components/ui/select";
import { formatLabel } from "@/utils/format-label";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import type { DepartmentTemplate, InstituteAffiliateForUser } from "@campus/api";
import RenderDepartmentsComboboxField from "./render-departments-field";

type ClubCreateFormProps = {
  onSubmit: (data: ClubCreateSchemaType) => void;
  affiliations: Array<InstituteAffiliateForUser>;
  templates: DepartmentTemplate[] | undefined;
  isPending?: boolean;
};

type StepKey = "preset" | "origin" | "access" | "units" | "details";

/** What each preset starts with. Everything can be changed later in Settings > Modules. */
const PRESET_INFO: Record<Preset, { label: string; help: string; unitLabel?: string }> = {
  [Preset.Simple]: {
    label: "Simple",
    help: "A few roles and nothing else. Good for small and local clubs.",
  },
  [Preset.University]: {
    label: "University",
    help: "Applications, interviews, leave requests and departments with leads and executives.",
    unitLabel: "Departments",
  },
  [Preset.Organization]: {
    label: "Organization",
    help: "Teams with leads and a manager role. Good for company and office clubs.",
    unitLabel: "Teams",
  },
};

const ClubCreateForm = (props: ClubCreateFormProps) => {
  const [stepIndex, setStepIndex] = React.useState(0);

  const form = useForm<ClubCreateSchemaType>({
    resolver: zodResolver(clubCreateSchema),
    mode: "onChange",
    defaultValues: {
      preset: Preset.Simple,
      name: "",
      privacy: Privacy.Public,
      about: "",
      scope: Scope.OPEN,
      access: Access.Instant,
      avatar: null,
      banner: null,
      department_templates: [],
      origin: "",
    },
  });

  const formId = useComponentId("create-club");

  const clubTemplatesWithLabel = React.useMemo(() => {
    return props.templates?.map((template) => ({
      value: template.id,
      label: template.name,
    })) || [];
  }, [props.templates]);

  // Only University and Organization clubs start with units.
  const preset = form.watch("preset");
  const unitLabel = PRESET_INFO[preset]?.unitLabel;
  const steps = React.useMemo<StepKey[]>(
    () => ["preset", "origin", "access", ...(unitLabel ? (["units"] as const) : []), "details"],
    [unitLabel],
  );
  const step = steps[Math.min(stepIndex, steps.length - 1)];

  // Units picked earlier don't apply once the preset has none.
  React.useEffect(() => {
    if (!unitLabel && (form.getValues("department_templates")?.length ?? 0) > 0) {
      form.setValue("department_templates", []);
    }
  }, [unitLabel, form]);

  const handleNext = React.useCallback(() => {
    setStepIndex((prev) => Math.min(prev + 1, steps.length - 1));
  }, [steps.length]);

  const handleBack = React.useCallback(() => {
    setStepIndex((prev) => Math.max(prev - 1, 0));
  }, []);

  const handleSubmit = React.useCallback((data: ClubCreateSchemaType) => {
    props.onSubmit(data);
  }, [props.onSubmit]);

  const getOriginLabel = React.useCallback((origin: string) => {
    return props.affiliations?.find(
      (affiliation) => affiliation.institute?.id === origin
    )?.institute?.name;
  }, [props.affiliations]);

  const getOriginCode = React.useCallback((origin: string) => {
    return props.affiliations?.find(
      (affiliation) => affiliation.institute?.id === origin
    )?.institute?.code;
  }, [props.affiliations]);

  const renderStepContent = React.useCallback(() => {
    switch (step) {
      case "preset":
        return (
          <Controller
            name="preset"
            control={form.control}
            render={({ field, fieldState }) => (
              <Field data-invalid={fieldState.invalid}>
                <FieldLabel>Club type</FieldLabel>
                <Select
                  name={field.name}
                  value={field.value}
                  onValueChange={field.onChange}
                >
                  <SelectTrigger
                    id="preset"
                    aria-invalid={fieldState.invalid}
                    className="w-full min-w-0"
                  >
                    <SelectValue placeholder="Select">
                      {PRESET_INFO[field.value as Preset]?.label}
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    <SelectSeparator />
                    {PresetOptions.map((option) => (
                      <SelectItem key={option} value={option}>
                        {PRESET_INFO[option].label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FieldLabel className="text-xs text-muted-foreground">
                  {PRESET_INFO[field.value as Preset]?.help} You can change this later in Settings.
                </FieldLabel>
                {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
              </Field>
            )}
          />
        );

      case "origin":
        return (
          <>
            <Controller
              name="origin"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel>Origin</FieldLabel>
                  <Select
                    name={field.name}
                    value={field.value}
                    onValueChange={field.onChange}
                    defaultValue={undefined}
                    disabled={!props.affiliations || props.affiliations.length === 0}
                  >
                    <SelectTrigger
                      id="origin"
                      aria-invalid={fieldState.invalid}
                      className="w-full min-w-0"
                    >
                      <SelectValue placeholder="Select">
                        {
                          getOriginLabel(field.value)
                        }
                      </SelectValue>
                    </SelectTrigger>
                    <SelectContent>
                      {props.affiliations.length > 1 && <SelectSeparator />}
                      {props.affiliations?.map((affiliation) => (
                        <SelectItem key={affiliation.id} value={affiliation.institute?.id}>
                          {`${formatLabel(affiliation.institute?.name)} (${affiliation.institute?.code})`}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {(!props.affiliations || props.affiliations.length === 0) && (
                    <FieldLabel className="text-xs text-orange-400">
                      You need to join an institute to create a club with an origin. You can claim one from the settings page.
                    </FieldLabel>
                  )}
                  <FieldLabel className="text-xs text-orange-400">
                    Clubs with no origin will be treated as a Local club.
                  </FieldLabel>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
            <Controller
              name="scope"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel>Scope</FieldLabel>
                  <Select
                    name={field.name}
                    value={field.value}
                    onValueChange={field.onChange}
                  >
                    <SelectTrigger
                      id="scope"
                      aria-invalid={fieldState.invalid}
                      className="w-full min-w-0"
                    >
                      <SelectValue placeholder="Select" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectSeparator />
                      {ScopeOptions.map((scope) => (
                        <SelectItem key={scope} value={scope}>
                          {formatLabel(scope)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
          </>
        );

      case "access":
        return (
          <>
            <Controller
              name="privacy"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel>Privacy</FieldLabel>
                  <Select
                    name={field.name}
                    value={field.value}
                    onValueChange={field.onChange}
                  >
                    <SelectTrigger
                      id="privacy"
                      aria-invalid={fieldState.invalid}
                      className="w-full min-w-0"
                    >
                      <SelectValue placeholder="Select" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectSeparator />
                      {PrivacyOptions.map((privacy) => (
                        <SelectItem key={privacy} value={privacy}>
                          {formatLabel(privacy)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
            <Controller
              name="access"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel>Access</FieldLabel>
                  <Select
                    name={field.name}
                    value={field.value}
                    onValueChange={field.onChange}
                  >
                    <SelectTrigger
                      id="access"
                      aria-invalid={fieldState.invalid}
                      className="w-full min-w-0"
                    >
                      <SelectValue placeholder="Select" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectSeparator />
                      {AccessOptions.map((mode) => (
                        <SelectItem key={mode} value={mode}>
                          {formatLabel(mode)}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
          </>
        );

      case "units":
        return (
          <Controller
            name="department_templates"
            control={form.control}
            render={({ field, fieldState }) => (
              <RenderDepartmentsComboboxField
                form={form}
                field={field}
                fieldState={fieldState}
                clubTemplatesWithLabel={clubTemplatesWithLabel}
                label={unitLabel}
              />
            )}
          />
        );

      case "details":
        return (
          <>
            <Controller
              name="name"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <Input
                    {...field}
                    id="name"
                    aria-invalid={fieldState.invalid}
                    placeholder="Name"
                    autoComplete="off"
                  />
                  <FieldLabel className="text-xs text-orange-400">
                    slug will be {`${form.watch("origin") ? getOriginCode(form.watch("origin")).toLowerCase() : "local"}-${form.watch("name") ? form.watch("name").toLowerCase().replace(/\s+/g, "-") : ""}`}
                  </FieldLabel>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
            <Controller
              name="about"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <Textarea
                    {...field}
                    id="about"
                    aria-invalid={fieldState.invalid}
                    placeholder="About"
                    autoComplete="off"
                  />
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
          </>
        );

      default:
        return null;
    }
  }, [step, form.control, props.affiliations, clubTemplatesWithLabel, unitLabel]);

  const renderStepButtons = React.useCallback(() => {
    const isFirstStep = stepIndex === 0;
    const isLastStep = step === "details";

    return (
      <Field orientation="horizontal" className="mt-4">
        {!isFirstStep && (
          <Button type="button" variant="outline" onClick={handleBack}>
            Back
          </Button>
        )}
        {isFirstStep && (
          <Button type="button" variant="outline" onClick={() => { form.reset(); setStepIndex(0); }}>
            Reset
          </Button>
        )}
        {!isLastStep ? (
          <Button type="button" onClick={handleNext}>
            Next
          </Button>
        ) : (
          <Button type="submit" form={formId} disabled={props?.isPending}>
            {props?.isPending ? (
              <>
                <Spinner />
                <p>Creating...</p>
              </>
            ) : (
              <p>Create Club</p>
            )}
          </Button>
        )}
      </Field>
    );
  }, [step, stepIndex, handleBack, handleNext, form, formId, props.isPending]);

  return (
    <form id={formId} onSubmit={form.handleSubmit(handleSubmit)}>
      <FieldGroup>
        {/* Step indicator */}
        <div className="flex items-center gap-2 mb-6">
          {steps.map((key, index) => (
            <div
              key={key}
              className={`flex-1 h-1 rounded-full transition-colors ${index <= stepIndex ? 'bg-accent' : 'bg-gray-200'
                }`}
            />
          ))}
        </div>

        {/* Step content */}
        <div className="space-y-4">
          {renderStepContent()}
        </div>

        {/* Step buttons */}
        {renderStepButtons()}
      </FieldGroup>
    </form>
  );
};

export default React.memo(ClubCreateForm);