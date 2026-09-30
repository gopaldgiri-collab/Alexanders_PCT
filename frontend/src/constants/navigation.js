/**
 * People-first information architecture (Meet. Connect. Date. Live.).
 * Every existing module keeps its route — the digital-life features simply move
 * into the secondary "My Life" area instead of dominating the interface.
 */
export const NAV_MODULES = [
  { id: "home", label: "Home", path: "/dashboard", enabled: true },
  { id: "discover", label: "Discover", path: "/discover", enabled: true },
  { id: "connections", label: "Connections", path: "/connections", enabled: true },
  { id: "messages", label: "Messages", path: "/messages", enabled: true, badge: "social" },
  { id: "experiences", label: "Experiences", path: "/experiences", enabled: true },
  { id: "world", label: "World", path: "/world", enabled: true },
  { id: "profile", label: "Profile", path: "/profile", enabled: true },
  // Secondary — My Life
  { id: "myhome", label: "My Life", path: "/my-home", enabled: true, secondary: true },
  { id: "assets", label: "My Assets", path: "/assets", enabled: true, secondary: true },
  { id: "work", label: "Work", path: "/work", enabled: true, secondary: true },
  { id: "business", label: "Business", path: "/business", enabled: true, secondary: true,
    description: "Build something and meet people through it." },
  { id: "wallet", label: "Wallet", path: "/wallet", enabled: true, secondary: true },
  { id: "market", label: "Marketplace", path: "/market", enabled: true, secondary: true },
  { id: "skills", label: "Skills", path: "/skills", enabled: true, secondary: true },
  { id: "products", label: "Create", path: "/products", enabled: true, secondary: true },
  { id: "events", label: "Events", path: "/events", enabled: false, badge: "Later",
    description: "Reserved — social experiences cover this today." },
];

/** Subtle semantic nav states; unlisted items keep the gold default. */
export const NAV_ACCENT = {
  discover: { active: "bg-discover-pale text-discover-deep", hover: "hover:text-discover-deep",
    tab: "text-discover-deep", bar: "shadow-[inset_2px_0_0_0_#9CCFE3]" },
  connections: { active: "bg-connect-pale text-connect-deep", hover: "hover:text-connect-deep",
    tab: "text-connect-deep", bar: "shadow-[inset_2px_0_0_0_#8FB8D8]" },
};

export const PRIMARY_NAV_IDS = ["home", "discover", "connections", "messages", "experiences",
  "world", "profile"];
export const PRIMARY_NAV = NAV_MODULES.filter((m) => PRIMARY_NAV_IDS.includes(m.id));

export const SECONDARY_NAV = [
  { id: "myhome", label: "My Life", path: "/my-home" },
  { id: "assets", label: "My Assets", path: "/assets" },
  { id: "work", label: "Work", path: "/work" },
  { id: "business", label: "Business", path: "/business" },
  { id: "wallet", label: "Wallet", path: "/wallet" },
  { id: "invite", label: "Invite friends", path: "/invite" },
  { id: "settings", label: "Settings", path: "/settings" },
];

/** Left-hand navigation: people first, then the digital life underneath. */
export const SIDEBAR_SECTIONS = [
  {
    id: "social",
    label: "People",
    items: [
      { id: "home", label: "Home", path: "/dashboard" },
      { id: "discover", label: "Discover", path: "/discover" },
      { id: "connections", label: "Connections", path: "/connections" },
      { id: "messages", label: "Messages", path: "/messages" },
      { id: "experiences", label: "Experiences", path: "/experiences" },
      { id: "world", label: "World", path: "/world" },
      { id: "profile", label: "Profile", path: "/profile" },
    ],
  },
  {
    id: "life",
    label: "My Life",
    items: [
      { id: "myhome", label: "My Life", path: "/my-home" },
      { id: "assets", label: "My Assets", path: "/assets" },
      { id: "market", label: "Marketplace", path: "/market" },
      { id: "work", label: "Work", path: "/work" },
      { id: "skills", label: "Skills", path: "/skills" },
      { id: "products", label: "Create", path: "/products" },
      { id: "business", label: "Business", path: "/business" },
      { id: "wallet", label: "Wallet", path: "/wallet" },
    ],
  },
  {
    id: "account",
    label: "Account",
    items: [
      { id: "notifications", label: "Notifications", path: "/notifications" },
      { id: "invite", label: "Invite friends", path: "/invite" },
      { id: "settings", label: "Settings", path: "/settings" },
    ],
  },
];

export const CITIZEN_DIRECTORY_TABS = [
  { id: "discover", label: "Discover" },
  { id: "directory", label: "Directory" },
  { id: "connections", label: "Connections" },
  { id: "requests", label: "Requests" },
];

export const COMING_SOON = NAV_MODULES.filter((m) => !m.enabled);

export const ASSET_CATEGORY_FILTERS = [
  { value: "ALL", label: "All" },
  { value: "PROPERTY", label: "Property" },
  { value: "VEHICLE", label: "Vehicles" },
  { value: "LAND", label: "Land" },
  { value: "BUILDING", label: "Buildings" },
  { value: "LANDMARK", label: "Landmarks" },
  { value: "DIGITAL_OBJECT", label: "Digital Objects" },
  { value: "EXPERIENCE", label: "Experiences" },
];

export const ASSET_SORTS = [
  { value: "NEWEST", label: "Newest" },
  { value: "OLDEST", label: "Oldest" },
  { value: "PRICE_ASC", label: "Price · low to high" },
  { value: "PRICE_DESC", label: "Price · high to low" },
];
