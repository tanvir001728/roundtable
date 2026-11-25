import { z } from "zod";

export const titleField = (whenEmpty: string) =>
  z.string().trim().min(1, whenEmpty).max(200, "Keep it to 200 characters or fewer.");
