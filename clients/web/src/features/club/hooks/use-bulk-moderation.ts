/**
 * Kick, ban or time out several members at once.
 *
 * There is no bulk endpoint: it calls the per-member endpoint for each one
 * (a few at a time), so one failure (e.g. a member who outranks you) doesn't
 * stop the rest. The state says how far it got and who failed and why; the
 * members list and sanctions are refetched once at the end.
 */
import React from "react";
import { useQueryClient } from "@tanstack/react-query";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import type { Member } from "@/features/club/http/membership.http";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";

export type BulkAction = "kick" | "ban" | "timeout";

export type BulkOptions = {
    reason?: string;
    /** Required for "timeout". */
    durationMinutes?: number;
};

export type BulkFailure = { member: Member; message: string };

export type BulkModerationState = {
    action: BulkAction | null;
    running: boolean;
    total: number;
    done: number;
    succeeded: Member[];
    failed: BulkFailure[];
    /** Finished at least once since the last reset. */
    finished: boolean;
};

const IDLE: BulkModerationState = {
    action: null, running: false, total: 0, done: 0, succeeded: [], failed: [], finished: false,
};

const CONCURRENCY = 3;

export function useBulkModeration(clubId: string) {
    const queryClient = useQueryClient();
    const [state, setState] = React.useState<BulkModerationState>(IDLE);

    const callFor = React.useCallback(
        (action: BulkAction, member: Member, options: BulkOptions) => {
            switch (action) {
                case "kick":
                    return club.admin.kick(clubId, member.username, options.reason);
                case "ban":
                    return club.admin.ban(clubId, member.username, options.reason);
                case "timeout":
                    return club.admin.timeout(clubId, member.username, {
                        duration_minutes: options.durationMinutes ?? 60,
                        reason: options.reason,
                    });
            }
        },
        [clubId],
    );

    /** Runs the action for every member; resolves with the final state. */
    const run = React.useCallback(
        async (action: BulkAction, members: Member[], options: BulkOptions = {}) => {
            const succeeded: Member[] = [];
            const failed: BulkFailure[] = [];
            setState({ ...IDLE, action, running: true, total: members.length });

            const queue = [...members];
            const worker = async () => {
                for (let member = queue.shift(); member; member = queue.shift()) {
                    try {
                        await callFor(action, member, options);
                        succeeded.push(member);
                    } catch (error) {
                        failed.push({ member, message: apiErrorMessage(error) });
                    }
                    setState((s) => ({ ...s, done: s.done + 1, succeeded: [...succeeded], failed: [...failed] }));
                }
            };
            await Promise.all(Array.from({ length: Math.min(CONCURRENCY, members.length) }, worker));

            await Promise.all(
                [clubKeys.members(clubId), clubKeys.sanctions(clubId)].map((queryKey) =>
                    queryClient.invalidateQueries({ queryKey }),
                ),
            );
            const final: BulkModerationState = {
                action, running: false, total: members.length, done: members.length,
                succeeded, failed, finished: true,
            };
            setState(final);
            return final;
        },
        [callFor, clubId, queryClient],
    );

    const reset = React.useCallback(() => setState(IDLE), []);

    return { ...state, run, reset };
}

export type BulkModeration = ReturnType<typeof useBulkModeration>;
