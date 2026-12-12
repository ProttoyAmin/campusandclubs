import { Input } from "design/components/ui/input";
import { useEffect, useId, useMemo } from "react";
import { CameraIcon } from "lucide-react";

type AvatarUploadProps = {
    username: string;
    currentAvatar?: string | null;
    /** The picked file, not uploaded yet. */
    avatar: File | null;
    onChange: (file: File | null) => void;
    disabled?: boolean;
};

/** A local preview for a picked file, revoked when it changes or unmounts. */
function useObjectUrl(file: File | null) {
    const url = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
    useEffect(() => () => {
        if (url) URL.revokeObjectURL(url);
    }, [url]);
    return url;
}

/**
 * Pick a profile photo. Only changes local state; the edit dialog uploads
 * it when the user presses Done.
 */
export function AvatarUpload({ username, currentAvatar, avatar, onChange, disabled }: AvatarUploadProps) {
    const inputId = useId();
    const picked = useObjectUrl(avatar);
    const previewUrl = picked ?? currentAvatar;

    const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
        const file = event.target.files?.[0];
        event.target.value = ""; // picking the same file again still fires onChange
        if (file) onChange(file);
    };

    return (
        <div className="flex flex-col items-center gap-2">
            <label htmlFor={inputId} className={disabled ? "pointer-events-none opacity-60" : "cursor-pointer"}>
                <div className="size-24 overflow-hidden rounded-full relative">
                    {previewUrl ? (
                        <img src={previewUrl} alt={`${username}'s avatar`} className="size-full object-cover" />
                    ) : (
                        <div className="flex size-full items-center justify-center bg-muted text-2xl font-medium">
                            {username[0]?.toUpperCase()}
                        </div>
                    )}
                    <div className="absolute inset-0 flex items-center justify-center bg-black/50 opacity-0 hover:opacity-100 transition-opacity rounded-full">
                        <CameraIcon className="text-white text-sm" />
                    </div>
                </div>
            </label>
            {avatar && (
                <button
                    type="button"
                    className="text-xs text-muted-foreground hover:underline"
                    onClick={() => onChange(null)}
                    disabled={disabled}
                >
                    Keep current photo
                </button>
            )}

            <Input
                id={inputId}
                type="file"
                accept="image/jpeg,image/png,image/gif,image/webp"
                className="hidden"
                onChange={handleFileChange}
                disabled={disabled}
            />
        </div>
    );
}
