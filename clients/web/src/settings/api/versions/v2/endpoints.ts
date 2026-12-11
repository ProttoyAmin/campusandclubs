/**
 * v2 endpoint paths, relative to `/api/v2/`. Empty until the backend ships
 * v2 routes. When one app moves, add its block here with the same shape as in
 * v1 and point that feature's client at `api.v2`.
 */
export const v2Endpoints = {} as const;

export type V2Endpoints = typeof v2Endpoints;
