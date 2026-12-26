import { z } from "zod";

const strongPasswordSchema = z
  .string()
  .min(8, "A senha deve ter pelo menos 8 caracteres.")
  .regex(/[A-Z]/, "Inclua ao menos uma letra maiúscula.")
  .regex(/[a-z]/, "Inclua ao menos uma letra minúscula.")
  .regex(/\d/, "Inclua ao menos um número.");

export const loginSchema = z.object({
  email: z.string().email("Informe um e-mail válido."),
  password: z.string().min(1, "Informe sua senha."),
});

export const registerSchema = z
  .object({
    full_name: z
      .string()
      .min(2, "Informe seu nome completo.")
      .max(180, "Nome muito longo."),
    email: z.string().email("Informe um e-mail válido."),
    institution: z.string().max(255).optional(),
    academic_degree: z.string().max(120).optional(),
    password: strongPasswordSchema,
    confirm_password: z.string(),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "As senhas não conferem.",
    path: ["confirm_password"],
  });

export const forgotPasswordSchema = z.object({
  email: z.string().email("Informe um e-mail válido."),
});

export const resetPasswordSchema = z
  .object({
    token: z.string().min(16, "Informe o token de redefinição válido."),
    new_password: strongPasswordSchema,
    confirm_password: z.string(),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "As senhas não conferem.",
    path: ["confirm_password"],
  });

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(1, "Informe sua senha atual."),
    new_password: strongPasswordSchema,
    confirm_password: z.string(),
  })
  .refine((data) => data.new_password === data.confirm_password, {
    message: "As senhas não conferem.",
    path: ["confirm_password"],
  });

export const profileUpdateSchema = z.object({
  full_name: z.string().min(2, "Informe seu nome completo.").max(180),
  institution: z.string().max(255).optional().or(z.literal("")),
  department: z.string().max(255).optional().or(z.literal("")),
  academic_degree: z.string().max(120).optional().or(z.literal("")),
  research_area: z.string().max(255).optional().or(z.literal("")),
  orcid: z.string().max(40).optional().or(z.literal("")),
  bio: z.string().max(2000).optional().or(z.literal("")),
  preferred_citation_style: z.enum(["ABNT", "APA", "IEEE", "VANCOUVER"]),
});

export type LoginFormValues = z.infer<typeof loginSchema>;
export type RegisterFormValues = z.infer<typeof registerSchema>;
export type ForgotPasswordFormValues = z.infer<typeof forgotPasswordSchema>;
export type ResetPasswordFormValues = z.infer<typeof resetPasswordSchema>;
export type ChangePasswordFormValues = z.infer<typeof changePasswordSchema>;
export type ProfileUpdateFormValues = z.infer<typeof profileUpdateSchema>;
