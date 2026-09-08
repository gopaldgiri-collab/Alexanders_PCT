export const NAV_MODULES = [
  { id: "home", label: "Home", path: "/dashboard", enabled: true },
  { id: "world", label: "World", path: "/world", enabled: false, badge: "Phase 7",
    description: "Persistent global cities, travel and digital land." },
  { id: "market", label: "Market", path: "/market", enabled: false, badge: "Phase 3",
    description: "Peer-to-peer exchange of digital assets and artifacts." },
  { id: "work", label: "Work", path: "/work", enabled: false, badge: "Phase 4",
    description: "Contracts, professions and earning inside Alexander." },
  { id: "create", label: "Create", path: "/create", enabled: false, badge: "Phase 6",
    description: "Studios for building products and creative output." },
  { id: "business", label: "Business", path: "/business", enabled: false, badge: "Phase 8",
    description: "Company formation, treasury and digital empires." },
  { id: "social", label: "Social", path: "/social", enabled: false, badge: "Phase 5",
    description: "Circles, alliances and citizen-to-citizen presence." },
  { id: "events", label: "Events", path: "/events", enabled: false, badge: "Phase 7",
    description: "Global summits, launches and live world moments." },
  { id: "wallet", label: "Wallet", path: "/wallet", enabled: true },
  { id: "profile", label: "Profile", path: "/profile", enabled: true },
];

export const COMING_SOON = NAV_MODULES.filter((m) => !m.enabled);
