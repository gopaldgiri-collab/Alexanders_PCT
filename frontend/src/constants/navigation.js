export const NAV_MODULES = [
  { id: "home", label: "Home", path: "/dashboard", enabled: true },
  { id: "world", label: "World", path: "/world", enabled: true },
  { id: "citizens", label: "Citizens", path: "/citizens", enabled: true },
  { id: "market", label: "Market", path: "/market", enabled: true },
  { id: "assets", label: "Assets", path: "/assets", enabled: true },
  { id: "myhome", label: "My Home", path: "/my-home", enabled: true },
  { id: "messages", label: "Messages", path: "/messages", enabled: true, badge: "social" },
  { id: "wallet", label: "Wallet", path: "/wallet", enabled: true },
  { id: "profile", label: "Profile", path: "/profile", enabled: true },
  { id: "work", label: "Work", path: "/work", enabled: false, badge: "Phase 6",
    description: "Contracts, professions and earning inside Alexander." },
  { id: "create", label: "Create", path: "/create", enabled: false, badge: "Phase 6",
    description: "Studios for building products and creative output." },
  { id: "business", label: "Business", path: "/business", enabled: false, badge: "Phase 8",
    description: "Company formation, treasury and digital empires." },
  { id: "events", label: "Events", path: "/events", enabled: false, badge: "Phase 7",
    description: "Global summits, launches and live world moments." },
];

/** Primary shell navigation: World · Market · Life · People. */
export const PRIMARY_NAV_IDS = ["home", "world", "citizens", "market", "assets", "myhome", "messages", "wallet", "profile"];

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
