import type { UserProfile } from '@campus/api';
// import DummyImage from "@/assets/570b6554a692c0e846848347ac0c3db6.jpg"
import { Avatar, AvatarFallback, AvatarImage } from 'design/components/ui/avatar';

const AboutProfile = ({ username, name, joined_at, avatar }: { username: string, name: string | null, joined_at: string, avatar: string | null }) => {
    return (
        <div className=''>
            {/* <pre>{JSON.stringify(user, null, 2)}</pre> */}
            <div className="flex items-center justify-between">
                <div className="flex flex-col gap-2 border-b w-full">
                    <p className="text-sm">Name</p>
                    <p className='text-sm text-muted-foreground'>{name ? `${name} (@${username})` : `@${username}`}</p>
                </div>
                <Avatar size="2xl">
                    {/* @ts-ignore */}
                    <AvatarImage src={avatar || undefined} />
                    <AvatarFallback>{username[0].toUpperCase()}</AvatarFallback>
                </Avatar>
            </div>

            {/* <div className="flex items-center justify-between mt-8">
                <div className="flex flex-col gap-2 border-b w-full">
                    <p className="text-sm">Affiliation</p>
                    <p className='text-sm text-muted-foreground'>{user.affiliations?.length > 0 ? user.affiliations[0].institute.name : "N/A"}</p>
                </div>
            </div> */}

            <div className="flex items-center justify-between mt-8">
                <div className="flex flex-col gap-2 w-full">
                    <p className="text-sm">Joined</p>
                    <p className='text-sm text-muted-foreground'>{new Date(joined_at).toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric'
                    })}</p>
                </div>
            </div>
        </div>
    )
}

export default AboutProfile;