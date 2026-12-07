"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Minus, Plus } from "lucide-react";
import { Controller, useForm, useWatch, type DefaultValues } from "react-hook-form";

import { MultiChoiceChips, SingleChoiceChips } from "@/components/p/choice-chips";
import { FormField, INPUT_CLASS } from "@/components/p/form-field";
import {
  ALLERGY_OPTIONS,
  BEVERAGE_OPTIONS,
  CUISINE_OPTIONS,
  DESSERT_OPTIONS,
  FAV_DISH_SUGGESTIONS,
  FOOD_TYPE_OPTIONS,
  HUNGER_OPTIONS,
  RESTRICTION_OPTIONS,
  SPICE_OPTIONS,
} from "@/components/p/guest-options";
import { ApiError } from "@/lib/http";
import { useSubmitGuestResponse } from "@/lib/mutations/parties";
import {
  guestFormSchema,
  MAX_CUISINES,
  MAX_PLUS_ONES,
  type GuestFormInput,
  type GuestFormValues,
  type GuestResponseCreate,
  type GuestResponseCreated,
} from "@/lib/types/guest";
import { cn } from "@/lib/utils";

// food_type and spice are required and start unpicked, so the guest makes a real choice.
const DEFAULT_VALUES: DefaultValues<GuestFormInput> = {
  name: "",
  plus_ones: 0,
  kids: false,
  restrictions: [],
  allergies: [],
  other_allergy: "",
  cuisines: [],
  fav_dish: "",
  beverage: null,
  hunger: null,
  dessert: null,
};

// Form values → POST body. Blank text becomes null, and answers that don't apply are reset
// (restrictions are for non-veg guests only, kids only when bringing someone).
function toRequest(values: GuestFormValues): GuestResponseCreate {
  return {
    name: values.name,
    food_type: values.food_type,
    spice: values.spice,
    plus_ones: values.plus_ones,
    kids: values.plus_ones > 0 && values.kids,
    restrictions: values.food_type === "non_veg" ? values.restrictions : [],
    allergies: values.allergies,
    other_allergy: values.other_allergy || null,
    cuisines: values.cuisines,
    fav_dish: values.fav_dish || null,
    beverage: values.beverage,
    hunger: values.hunger,
    dessert: values.dessert,
  };
}

function submitErrorMessage(error: Error): string {
  if (error instanceof ApiError) {
    if (error.status === 409) return "This party just stopped taking responses.";
    if (error.status === 404) return "This party doesn't exist anymore.";
    if (error.status === 422) return "Some answers didn't go through. Check the form and try again.";
  }
  return "Couldn't send your answers. Check your connection and try again.";
}

// The guest's food preference form (PRD section 6). Required: name, food type, spice.
export function GuestForm({
  partyId,
  onSubmitted,
}: {
  partyId: string;
  onSubmitted: (created: GuestResponseCreated) => void;
}) {
  const submit = useSubmitGuestResponse(partyId);
  const {
    control,
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<GuestFormInput, unknown, GuestFormValues>({
    resolver: zodResolver(guestFormSchema),
    defaultValues: DEFAULT_VALUES,
  });

  const foodType = useWatch({ control, name: "food_type" });
  const plusOnes = useWatch({ control, name: "plus_ones" });

  const onSubmit = handleSubmit((values) => {
    submit.mutate(toRequest(values), { onSuccess: onSubmitted });
  });

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-8">
      {/* ── Required ─────────────────────────────────────────────────────────────── */}
      <FormField
        as="div"
        label="Your name"
        labelFor="guest-name"
        required
        error={errors.name?.message}
        errorId="guest-name-error"
      >
        <input
          id="guest-name"
          type="text"
          autoComplete="given-name"
          placeholder="e.g. Riya"
          aria-invalid={errors.name ? true : undefined}
          aria-describedby={errors.name ? "guest-name-error" : undefined}
          className={INPUT_CLASS}
          {...register("name")}
        />
      </FormField>

      <FormField
        label="What do you eat?"
        required
        error={errors.food_type?.message}
        errorId="food-type-error"
      >
        <Controller
          control={control}
          name="food_type"
          render={({ field, fieldState }) => (
            <SingleChoiceChips
              name={field.name}
              options={FOOD_TYPE_OPTIONS}
              value={field.value}
              onChange={(value) => {
                field.onChange(value);
                // Restrictions only apply to non-veg guests; drop them on any other pick.
                if (value !== "non_veg") setValue("restrictions", []);
              }}
              onBlur={field.onBlur}
              describedBy={fieldState.invalid ? "food-type-error" : undefined}
              inputRef={field.ref}
            />
          )}
        />
      </FormField>

      {foodType === "non_veg" && (
        <FormField
          label="Anything you skip?"
          hint="Pick any that apply."
          error={errors.restrictions?.message}
          errorId="restrictions-error"
        >
          <Controller
            control={control}
            name="restrictions"
            render={({ field }) => (
              <MultiChoiceChips
                options={RESTRICTION_OPTIONS}
                value={field.value}
                onChange={field.onChange}
                onBlur={field.onBlur}
                describedBy={errors.restrictions ? "restrictions-error" : undefined}
              />
            )}
          />
        </FormField>
      )}

      <FormField label="Spice level" required error={errors.spice?.message} errorId="spice-error">
        <Controller
          control={control}
          name="spice"
          render={({ field, fieldState }) => (
            <SingleChoiceChips
              name={field.name}
              options={SPICE_OPTIONS}
              value={field.value}
              onChange={field.onChange}
              onBlur={field.onBlur}
              describedBy={fieldState.invalid ? "spice-error" : undefined}
              inputRef={field.ref}
            />
          )}
        />
      </FormField>

      <FormField
        label="Any allergies?"
        hint="The agent never picks a dish with these."
        error={errors.allergies?.message ?? errors.other_allergy?.message}
        errorId="allergies-error"
      >
        <div className="flex flex-col gap-3">
          <Controller
            control={control}
            name="allergies"
            render={({ field }) => (
              <MultiChoiceChips
                options={ALLERGY_OPTIONS}
                value={field.value}
                onChange={field.onChange}
                onBlur={field.onBlur}
              />
            )}
          />
          <label htmlFor="other-allergy" className="sr-only">
            Other allergy
          </label>
          <input
            id="other-allergy"
            type="text"
            placeholder="Something else? e.g. sesame"
            aria-invalid={errors.other_allergy ? true : undefined}
            aria-describedby={errors.other_allergy ? "allergies-error" : undefined}
            className={INPUT_CLASS}
            {...register("other_allergy")}
          />
        </div>
      </FormField>

      {/* ── Optional ─────────────────────────────────────────────────────────────── */}
      <div className="flex items-center gap-3">
        <span className="font-mono text-[13px] text-brand">{"// optional"}</span>
        <span className="text-sm text-subtle">helps the agent pick better</span>
        <span aria-hidden className="h-px flex-1 bg-line" />
      </div>

      <FormField label="Bringing anyone?" hint={`Up to ${MAX_PLUS_ONES} people.`}>
        <div className="flex flex-col gap-3">
          <Controller
            control={control}
            name="plus_ones"
            render={({ field }) => (
              <div className="flex items-center gap-4">
                <StepButton
                  label="One less"
                  disabled={field.value <= 0}
                  onClick={() => {
                    const next = field.value - 1;
                    field.onChange(next);
                    if (next === 0) setValue("kids", false);
                  }}
                >
                  <Minus className="size-4" aria-hidden />
                </StepButton>
                <output
                  aria-live="polite"
                  className="min-w-16 text-center font-heading text-2xl font-semibold"
                >
                  +{field.value}
                </output>
                <StepButton
                  label="One more"
                  disabled={field.value >= MAX_PLUS_ONES}
                  onClick={() => field.onChange(field.value + 1)}
                >
                  <Plus className="size-4" aria-hidden />
                </StepButton>
              </div>
            )}
          />
          {plusOnes > 0 && (
            <label className="inline-flex min-h-11 w-fit cursor-pointer select-none items-center gap-3 rounded-full border border-line-strong px-4 py-2.5 text-sm text-paper transition-colors hover:border-subtle has-checked:border-brand has-checked:bg-brand/10 has-checked:text-brand has-focus-visible:ring-2 has-focus-visible:ring-ring/60">
              <input type="checkbox" className="size-4 accent-brand" {...register("kids")} />
              Kids among them
            </label>
          )}
        </div>
      </FormField>

      <FormField
        label="Cuisines you'd love"
        hint={`Pick up to ${MAX_CUISINES}.`}
        error={errors.cuisines?.message}
        errorId="cuisines-error"
      >
        <Controller
          control={control}
          name="cuisines"
          render={({ field }) => (
            <MultiChoiceChips
              options={CUISINE_OPTIONS}
              value={field.value}
              onChange={field.onChange}
              onBlur={field.onBlur}
              max={MAX_CUISINES}
              exclusive="anything"
              describedBy={errors.cuisines ? "cuisines-error" : undefined}
            />
          )}
        />
      </FormField>

      <FormField
        as="div"
        label="Favourite dish"
        labelFor="fav-dish"
        error={errors.fav_dish?.message}
        errorId="fav-dish-error"
      >
        <div className="flex flex-col gap-3">
          <input
            id="fav-dish"
            type="text"
            placeholder="e.g. Paneer tikka"
            aria-invalid={errors.fav_dish ? true : undefined}
            aria-describedby={errors.fav_dish ? "fav-dish-error" : undefined}
            className={INPUT_CLASS}
            {...register("fav_dish")}
          />
          <div className="flex flex-wrap gap-2">
            {FAV_DISH_SUGGESTIONS.map((dish) => (
              <button
                key={dish}
                type="button"
                onClick={() => setValue("fav_dish", dish, { shouldValidate: true })}
                className="inline-flex min-h-9 items-center rounded-full border border-line px-3.5 py-1.5 font-mono text-xs text-muted-foreground transition-colors hover:border-subtle hover:text-paper"
              >
                {dish}
              </button>
            ))}
          </div>
        </div>
      </FormField>

      <FormField label="Something to drink?">
        <Controller
          control={control}
          name="beverage"
          render={({ field }) => (
            <SingleChoiceChips
              name={field.name}
              options={BEVERAGE_OPTIONS}
              value={field.value}
              onChange={field.onChange}
              onBlur={field.onBlur}
              allowClear
            />
          )}
        />
      </FormField>

      <FormField label="How hungry will you be?">
        <Controller
          control={control}
          name="hunger"
          render={({ field }) => (
            <SingleChoiceChips
              name={field.name}
              options={HUNGER_OPTIONS}
              value={field.value}
              onChange={field.onChange}
              onBlur={field.onBlur}
              allowClear
            />
          )}
        />
      </FormField>

      <FormField label="Dessert?">
        <Controller
          control={control}
          name="dessert"
          render={({ field }) => (
            <SingleChoiceChips
              name={field.name}
              options={DESSERT_OPTIONS}
              value={field.value}
              onChange={field.onChange}
              onBlur={field.onBlur}
              allowClear
            />
          )}
        />
      </FormField>

      {/* ── Submit ───────────────────────────────────────────────────────────────── */}
      <div className="flex flex-col gap-3">
        {submit.isError && (
          <p
            role="alert"
            className="rounded-xl border border-danger/40 bg-danger/10 px-4 py-3 text-sm text-danger"
          >
            {submitErrorMessage(submit.error)}
          </p>
        )}
        <button
          type="submit"
          disabled={submit.isPending}
          className="inline-flex min-h-[52px] w-full items-center justify-center gap-2.5 rounded-xl bg-brand px-[26px] py-4 text-[17px] font-semibold text-ink transition-colors hover:bg-brand/90 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submit.isPending ? (
            "Sending…"
          ) : (
            <>
              Send my preferences
              <ArrowRight className="size-[18px]" aria-hidden />
            </>
          )}
        </button>
        <p className="text-center font-mono text-xs text-subtle">
          only the host sees your answers · no sign-up
        </p>
      </div>
    </form>
  );
}

function StepButton({
  label,
  disabled,
  onClick,
  children,
}: {
  label: string;
  disabled: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      disabled={disabled}
      onClick={onClick}
      className={cn(
        "grid size-11 place-items-center rounded-full border border-line-strong text-paper transition-colors",
        "hover:border-subtle disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:border-line-strong",
      )}
    >
      {children}
    </button>
  );
}
