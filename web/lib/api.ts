import createClient from "openapi-fetch";

import type { components, paths } from "./api-types";

export const api = createClient<paths>();

export type Schemas = components["schemas"];

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string | undefined,
    message: string,
  ) {
    super(message);
  }
}

type Result<T> = { data?: T; error?: unknown; response: Response };

export function toApiError(response: Response, error: unknown): ApiError {
  const problem = (error ?? {}) as { code?: string; detail?: string };
  return new ApiError(response.status, problem.code, problem.detail ?? response.statusText);
}

export async function unwrap<T>(request: Promise<Result<T>>): Promise<T> {
  const { data, error, response } = await request;
  if (!response.ok) throw toApiError(response, error);
  return data as T;
}
