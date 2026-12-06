import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import dummyImage from "@/assets/Manga.jpeg";

/** Small square club avatar used as a menu icon (sidebar club list). */
export function ClubMenuAvatar({ name, src }: { name: string; src?: string | null }) {
  return (
    <Avatar size="sm" className="shrink-0 rounded-md">
      <AvatarImage src={src || dummyImage} alt={name} />
      <AvatarFallback className="rounded-md text-[8px]">{name.charAt(0)}</AvatarFallback>
    </Avatar>
  );
}
