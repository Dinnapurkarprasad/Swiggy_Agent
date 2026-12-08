"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, LoaderCircle } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { PRIMARY_BUTTON, SECONDARY_BUTTON } from "@/components/host/buttons";
import { InlineError } from "@/components/host/notice";
import { FormField, INPUT_CLASS } from "@/components/p/form-field";
import { errorMessage } from "@/lib/errors";
import { localInputToIso, toLocalInput } from "@/lib/format";
import { useCreateParty } from "@/lib/mutations/host";
import type { PartyCreated } from "@/lib/types/party";

// Same rules as PartyCreate in app/schemas/party.py: a name, a time in the future, an
// optional RSVP deadline before the party, an optional budget per person.
const schema = z
  .object({
    name: z.string().trim().min(1, "Give the party a name").max(100, "Keep it under 100 characters"),
    party_at: z
      .string()
      .min(1, "When is it?")
      .refine((v) => new Date(v).getTime() > Date.now(), "Pick a time in the future"),
    rsvp_deadline: z.string(),
    budget_rs: z
      .string()
      .trim()
      .refine((v) => v === "" || (/^\d+$/.test(v) && Number(v) <= 100_000), "Whole rupees only"),
  })
  .refine((f) => !f.rsvp_deadline || new Date(f.rsvp_deadline).getTime() > Date.now(), {
    error: "Pick a time in the future",
    path: ["rsvp_deadline"],
  })
  .refine(
    (f) => !f.rsvp_deadline || !f.party_at || new Date(f.rsvp_deadline) < new Date(f.party_at),
    { error: "The RSVP deadline must be before the party", path: ["rsvp_deadline"] },
  );

type Values = z.infer<typeof schema>;

function defaultPartyTime(): string {
  // Next Saturday, 8 pm.
  const d = new Date();
  d.setDate(d.getDate() + ((6 - d.getDay() + 7) % 7 || 7));
  d.setHours(20, 0, 0, 0);
  return toLocalInput(d);
}

export function CreatePartyForm({
  onCreated,
  onCancel,
}: {
  onCreated: (party: PartyCreated) => void;
  onCancel?: () => void;
}) {
  const create = useCreateParty();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { name: "", party_at: defaultPartyTime(), rsvp_deadline: "", budget_rs: "" },
  });

  const onSubmit = handleSubmit((values) =>
    create.mutate(
      {
        name: values.name.trim(),
        party_at: localInputToIso(values.party_at),
        rsvp_deadline: values.rsvp_deadline ? localInputToIso(values.rsvp_deadline) : null,
        budget_per_person_paise: values.budget_rs ? Number(values.budget_rs) * 100 : null,
      },
      { onSuccess: onCreated },
    ),
  );

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-6">
      <FormField
        as="div"
        label="Party name"
        labelFor="party-name"
        required
        error={errors.name?.message}
        errorId="party-name-error"
      >
        <input
          id="party-name"
          autoFocus
          placeholder="Diwali dinner at mine"
          aria-invalid={Boolean(errors.name)}
          aria-describedby={errors.name ? "party-name-error" : undefined}
          className={INPUT_CLASS}
          {...register("name")}
        />
      </FormField>

      <div className="grid gap-6 sm:grid-cols-2">
        <FormField
          as="div"
          label="When"
          labelFor="party-at"
          required
          error={errors.party_at?.message}
          errorId="party-at-error"
        >
          <input
            id="party-at"
            type="datetime-local"
            aria-invalid={Boolean(errors.party_at)}
            aria-describedby={errors.party_at ? "party-at-error" : undefined}
            className={`${INPUT_CLASS} [color-scheme:dark]`}
            {...register("party_at")}
          />
        </FormField>
        <FormField
          as="div"
          label="RSVP by"
          hint="Optional"
          labelFor="rsvp"
          error={errors.rsvp_deadline?.message}
          errorId="rsvp-error"
        >
          <input
            id="rsvp"
            type="datetime-local"
            aria-invalid={Boolean(errors.rsvp_deadline)}
            aria-describedby={errors.rsvp_deadline ? "rsvp-error" : undefined}
            className={`${INPUT_CLASS} [color-scheme:dark]`}
            {...register("rsvp_deadline")}
          />
        </FormField>
      </div>

      <FormField
        as="div"
        label="Budget per person"
        hint="Optional. The agent tries to stay under it."
        labelFor="budget"
        error={errors.budget_rs?.message}
        errorId="budget-error"
      >
        <div className="relative">
          <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-subtle">
            ₹
          </span>
          <input
            id="budget"
            inputMode="numeric"
            placeholder="300"
            aria-invalid={Boolean(errors.budget_rs)}
            aria-describedby={errors.budget_rs ? "budget-error" : undefined}
            className={`${INPUT_CLASS} pl-8`}
            {...register("budget_rs")}
          />
        </div>
      </FormField>

      {create.isError && <InlineError>{errorMessage(create.error)}</InlineError>}

      <div className="flex flex-wrap gap-3">
        <button type="submit" disabled={create.isPending} className={PRIMARY_BUTTON}>
          {create.isPending ? (
            <LoaderCircle className="size-4 animate-spin" aria-hidden />
          ) : (
            <ArrowRight className="size-4" aria-hidden />
          )}
          Create party
        </button>
        {onCancel && (
          <button type="button" onClick={onCancel} className={SECONDARY_BUTTON}>
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
