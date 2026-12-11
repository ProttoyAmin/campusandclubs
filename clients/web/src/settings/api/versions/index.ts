import { v1Endpoints } from "./v1/endpoints";
import { v2Endpoints } from "./v2/endpoints";

export * from "./registry";
export type { V1Endpoints } from "./v1/endpoints";
export type { V2Endpoints } from "./v2/endpoints";

/** Endpoint paths per version: `endpoints.v1.clubs.base`. */
export const endpoints = {
    v1: v1Endpoints,
    v2: v2Endpoints,
} as const;
