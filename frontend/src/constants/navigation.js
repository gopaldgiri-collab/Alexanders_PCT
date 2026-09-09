export const NAV_MODULES = [
  { id: "home", label: "Home", path: "/dashboard", enabled: true },
  { id: "world", label: "World", path: "/world", enabled: true },
  { id: "citizens", label: "Citizens", path: "/citizens", enabled: true },
  { id: "market", label: "Market", path: "/market", enabled: true },
  { id: "assets", label: "Assets", path: "/assets", enabled: true },
  { id: "myhome", label: "My Home", path: "/my-home", enabled: true },
  { id: "messages", label: "Messages", path: "/messages", enabled: true, badge: "social" },
  { id: "work", label: "Work", path: "/work", enabled: true },
  { id: "skills", label: "Skills", path: "/skills", enabled: true },
  { id: "products", label: "Create", path: "/products", enabled: true },
  { id: "wallet", label: "Wallet", path: "/wallet", enabled: true },
  { id: "profile", label: "Profile", path: "/profile", enabled: true },
  { id: "business", label: "Business", path: "/business", enabled: true,
    description: "Company formation, treasury and digital empires." },
  { id: "events", label: "Events", path: "/events", enabled: false, badge: "Phase 8",
    description: "Global summits, launches and live world moments." },
];

/** Primary shell navigation: World · Market · Life · People. */
export const PRIMARY_NAV_IDS = ["home", "world", "work", "business", "market", "citizens",
  "messages"];

/**
 * Grouped left-hand navigation for the Digital Life Command Center.
 * Sections mirror the citizen's life: their world, their society, their work
 * and their creations. Existing routes are reused — nothing is duplicated.
 */
export const SIDEBAR_SECTIONS = [
  {
    id: "my-world",
    label: "My World",
    items: [
      { id: "home", label: "Dashboard", path: "/dashboard" },
      { id: "world", label: "World", path: "/world" },
      { id: "myhome", label: "My Home", path: "/my-home" },
      { id: "assets", label: "My Assets", path: "/assets" },
      { id: "market", label: "Marketplace", path: "/market" },
      { id: "wallet", label: "Wallet", path: "/wallet" },
    ],
  },
  {
    id: "society",
    label: "Society",
    items: [
      { id: "citizens", label: "Citizens", path: "/citizens" },
      { id: "connections", label: "Connections", path: "/citizens?tab=connections" },
      { id: "messages", label: "Messages", path: "/messages" },
      { id: "notifications", label: "Notifications", path: "/notifications" },
    ],
  },
  {
    id: "work",
    label: "Work",
    items: [
      { id: "work", label: "Work Market", path: "/work" },
      { id: "mywork", label: "My Work", path: "/work?tab=mine" },
      { id: "skills", label: "Skills", path: "/skills" },
      { id: "learning", label: "Learning", path: "/skills?tab=learning" },
    ],
  },
  {
    id: "business",
    label: "Business",
    items: [
      { id: "business", label: "Discover", path: "/business" },
      { id: "mybusinesses", label: "My Businesses", path: "/business/mine" },
      { id: "createbusiness", label: "Create Business", path: "/business/new" },
      { id: "businessjobs", label: "Opportunities", path: "/work?tab=market" },
    ],
  },
  {
    id: "create",
    label: "Create",
    items: [
      { id: "products", label: "Digital Products", path: "/products" },
      { id: "myproducts", label: "My Creations", path: "/products?tab=mine" },
      { id: "creatework", label: "Post Work", path: "/work?tab=create" },
    ],
  },
  {
    id: "system",
    label: "System",
    items: [
      { id: "profile", label: "My Profile", path: "/profile" },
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
