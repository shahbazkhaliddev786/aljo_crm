"use client";

import { useMutation } from "@tanstack/react-query";
import Link from "next/link";

import { AuthField, AuthForm } from "@/features/auth/auth-form";
import { changeSession } from "@/features/auth/session";
import { registerMutation } from "@/lib/api/generated/@tanstack/react-query.gen";

export function RegisterForm() {
  const register = useMutation({
    ...registerMutation(),
    onSuccess: () => changeSession("/contacts"),
  });

  return (
    <AuthForm
      title="Create your account"
      submitLabel="Create account"
      isPending={register.isPending || register.isSuccess}
      error={register.error}
      onSubmit={(form) =>
        register.mutate({
          body: {
            name: String(form.get("name")),
            email: String(form.get("email")),
            password: String(form.get("password")),
          },
        })
      }
      footer={
        <>
          Already have an account?{" "}
          <Link href="/login" className="text-foreground underline underline-offset-4">
            Sign in
          </Link>
        </>
      }
    >
      <AuthField name="name" label="Name" autoComplete="name" maxLength={100} />
      <AuthField name="email" label="Email" type="email" autoComplete="username" maxLength={320} />
      <AuthField
        name="password"
        label="Password"
        type="password"
        autoComplete="new-password"
        minLength={12}
        maxLength={128}
        hint="Use at least 12 characters."
      />
    </AuthForm>
  );
}
