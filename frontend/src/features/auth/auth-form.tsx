import type { ComponentProps, ReactNode, SubmitEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getErrorMessage } from "@/lib/api/errors";

type AuthFormProps = {
  title: string;
  submitLabel: string;
  isPending: boolean;
  error: unknown;
  onSubmit: (form: FormData) => void;
  footer: ReactNode;
  children: ReactNode;
};

/** The layout that the sign-in and registration forms share. */
export function AuthForm(props: AuthFormProps) {
  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    props.onSubmit(new FormData(event.currentTarget));
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h1>{props.title}</h1>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* POST keeps the password out of the URL if JavaScript hasn't loaded yet. */}
        <form method="post" onSubmit={handleSubmit} className="space-y-4">
          {props.children}
          {props.error ? (
            <p role="alert" className="text-sm text-destructive">
              {getErrorMessage(props.error)}
            </p>
          ) : null}
          <Button type="submit" className="w-full" disabled={props.isPending}>
            {props.isPending ? "Please wait…" : props.submitLabel}
          </Button>
        </form>
        <p className="text-center text-sm text-muted-foreground">{props.footer}</p>
      </CardContent>
    </Card>
  );
}

type AuthFieldProps = ComponentProps<typeof Input> & { name: string; label: string; hint?: string };

export function AuthField({ name, label, hint, ...input }: AuthFieldProps) {
  const hintId = hint ? `${name}-hint` : undefined;
  return (
    <div className="space-y-2">
      <Label htmlFor={name}>{label}</Label>
      <Input id={name} name={name} required aria-describedby={hintId} {...input} />
      {hint && (
        <p id={hintId} className="text-xs text-muted-foreground">
          {hint}
        </p>
      )}
    </div>
  );
}
