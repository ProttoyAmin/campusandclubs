import React, { useRef } from "react";
import { useParams, Outlet, useLocation } from "react-router-dom";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import ProfileLayoutHeader from "@/features/user/components/layout/layout-header";
import { useUser } from "@/features/user/hooks/user.hooks";
import type { UserResponse } from "@/features/user/api/user.client";
import { useSession } from "@/features/auth/hooks";
import type { AppSession } from "@/features/auth/services/authentication";
import { useScrollRestoration } from "@/shared/hooks/use-scroll-restoration";
import Create from "@/components/create";
import EmptyState from "@/shared/components/empty-state";
import { HugeiconsIcon } from "@hugeicons/react";
import { Upload01Icon } from "@hugeicons/core-free-icons";
import type { UserDetail } from "@campus/api";

export type UserProfileLayoutProps = {
  user: UserResponse;
  currentUser: AppSession;
  isLoading: boolean;
};

export const UserProfileLayout: React.FC = () => {
  const { username } = useParams();
  const { user } = useUser(username as string);
  const { data: currentUser } = useSession();
  const pageHeader = usePageHeader();
  const scrollRef = useRef<HTMLDivElement>(null);
  const location = useLocation();
  useScrollRestoration(scrollRef, location.key);

  if (user.isError) {
        return (
            <EmptyState
                title={user.error?.errors?.[0]?.message || 'Error loading posts'}
                description='Failed to load posts'
                icon={<HugeiconsIcon icon={Upload01Icon} className="size-6 text-gray-400" />}
            />
        )
    }

  return (
    <section className="relative flex flex-col gap-4 max-w-3xl justify-around mx-auto md:px-4 md:rounded-b-4xl">
      <div className="sticky top-0 z-50 bg-background">
        {pageHeader.actions ?? (
          <ProfileLayoutHeader
            user={user.data as UserDetail}
            currentUser={currentUser as AppSession}
            isLoading={user.isLoading}
          />
        )}
      </div>
      <div
        ref={scrollRef}
        className="w-full rounded-none md:rounded-xl overflow-x-hidden gap-0 overflow-y-auto scrollbar-none p-0 md:px-6"
      >
        <Outlet
          context={{ user: user.data, currentUser, isLoading: user.isLoading }}
        />
      </div>
      <div className="fixed bottom-14 right-5 md:right-20 bg-background rounded-md border shadow-md">
        <Create />
      </div>
    </section>
  );
};
