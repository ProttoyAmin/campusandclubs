/**
 * @deprecated Replaced by `api.v1.auth` from "@/settings/api" (see api.ts).
 * Kept so old imports keep compiling.
 */
import { api } from "../api";

export const v1PublicClient = {
    get client() {
        return api.v1.auth;
    },
};
