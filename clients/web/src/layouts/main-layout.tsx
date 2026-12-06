import React, { useRef } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Guard from "@/guards/guard";
import { Toaster } from "design/components/ui/toast";
import { useScrollRestoration } from "@/shared/hooks/use-scroll-restoration";
import { AppSidebar } from "@/shared/components/app-sidebar";
import { SidebarProvider } from "design/components/ui/sidebar";
import { RealtimeProvider } from "@/realtime";

const MainLayout: React.FC = () => {
  const scrollRef = useRef<HTMLDivElement>(null);
  const location = useLocation();
  useScrollRestoration(scrollRef, location.key);

  return (
    <Guard>
      <SidebarProvider defaultOpen={false}>
        {/* Opens the websocket and listens to every global event (chat, notifications).
            See src/realtime/use-global-socket-events.ts */}
        <RealtimeProvider>
          <div
            className="
              grid min-h-screen w-full
              grid-cols-1
              md:grid-cols-[auto_minmax(0,1fr)_auto]
              lg:grid-cols-[1fr_content-fit_auto]
            "
          >
            <div className="hidden md:block">
              <AppSidebar />
            </div>
            <main ref={scrollRef} className="grid-2 w-full">
              <Outlet />
            </main>
            <aside className="grid-3 hidden md:block justify-self-start">

            </aside>
          </div>
          <Toaster />
        </RealtimeProvider>
      </SidebarProvider>
    </Guard>
  );
};

export default MainLayout;
