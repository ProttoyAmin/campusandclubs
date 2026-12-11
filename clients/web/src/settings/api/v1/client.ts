/**
 * @deprecated Replaced by `api.v1.user` from "@/settings/api" (see api.ts).
 * Kept so old imports keep compiling.
 */
import { api } from "../api";

export const v1Client = {
    get client() {
        return api.v1.user;
    },
};
