import { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldLabel,
} from "design/components/ui/field";
import { Switch } from "design/components/ui/switch";
import { toast } from "design/components/ui/toast";
import { userKeys } from "@/features/user/queries/keys";
import { useReadReceiptsMutation } from "../mutations";

/**
 * Read receipts preference. Reciprocal: when off, others don't see that I've
 * seen their messages, and I don't see theirs ("Sent" + time ago only).
 */
const ReadReceiptsSwitch = ({ initial = true }: { initial?: boolean }) => {
    const [enabled, setEnabled] = useState<boolean>(initial);
    // The saved value can arrive after the first render (privacy settings query).
    useEffect(() => setEnabled(initial), [initial]);
    const qc = useQueryClient();
    const mutation = useReadReceiptsMutation({
        onSuccess: () => qc.invalidateQueries({ queryKey: userKeys.privacy() }),
    });

    const onChange = (next: boolean) => {
        setEnabled(next);
        mutation.mutate(next, {
            onError: () => {
                setEnabled(!next);
                toast.add({ title: "Couldn't update read receipts", description: "Try again." });
            },
        });
    };

    return (
        <Field orientation="horizontal">
            <FieldContent className="w-full">
                <FieldLabel htmlFor="switch-read-receipts" className="font-semibold text-md">
                    Read receipts
                </FieldLabel>
                <FieldDescription className="text-sm">
                    When this is on, people can see when you've seen their messages. If you turn it off, you
                    won't see read receipts from others either; your messages show only "Sent" and when.
                </FieldDescription>
            </FieldContent>
            <Switch
                id="switch-read-receipts"
                checked={enabled}
                disabled={mutation.isPending}
                onCheckedChange={onChange}
            />
        </Field>
    );
};

export default ReadReceiptsSwitch;
