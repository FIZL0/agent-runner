import type { PluginClientContext, PluginSidebarItemProps } from "@getpaseo/plugin/client";
import { SidebarRow } from "@getpaseo/plugin/client/ui";
import { NeedsScreen } from "./client/needs";

// F922: agent-runner's Needs you as a Paseo screen, opened from the sidebar or from a notification.
function NeedsItem({ currentScreen, openScreen }: PluginSidebarItemProps) {
  return (
    <SidebarRow
      icon="Inbox"
      label="Needs you"
      active={currentScreen?.screenId === "needs"}
      onPress={() => openScreen({ screenId: "needs" })}
    />
  );
}

export default function contribute(client: PluginClientContext) {
  client.addScreen({ id: "needs", title: "Needs you", Component: NeedsScreen });
  client.addSidebarHeaderItem({ id: "needs", title: "Needs you", Component: NeedsItem });
  return () => {};
}
