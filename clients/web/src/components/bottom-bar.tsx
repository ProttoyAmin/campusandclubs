import { mainMenu } from "@/config/menu";
import { useMe } from "@/features/user/hooks/user.hooks";
import NavTabs from "./nav-tabs";
interface BottomBarProps {
  className?: string;
}

const BottomBar: React.FC<BottomBarProps> = (props) => {
  const { data: currentUser } = useMe();

  return (
    <header className={`${props.className}`}>
      <NavTabs
        menu={mainMenu(currentUser?.username || '')}
        className="flex w-full justify-center"
        itemsClassName="justify-center flex-1"
        variant="gooey-tab"
        onlyIcon
      />
    </header>
  );
};

export default BottomBar;
