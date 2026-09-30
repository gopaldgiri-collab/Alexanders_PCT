import { Compass, Crown, Heart, Handshake } from "lucide-react";
import { MARKETING_IMAGES } from "@/constants/marketing";

const u = (id) => `https://images.unsplash.com/${id}?crop=entropy&cs=srgb&fm=jpg&q=85&w=900`;
const px = (id) => `https://images.pexels.com/photos/${id}/pexels-photo-${id}.jpeg?auto=compress&cs=tinysrgb&w=900`;

export const PEOPLE_IMAGES = {
  aarohi: u("photo-1725611224180-4a50ef13a0e8"),
  rohan: u("photo-1779290851733-6d5205b0a611"),
  mira: u("photo-1723189038268-3ef8fd518ad9"),
  kabir: u("photo-1762708546645-65ee9ccedfae"),
  leo: px("17910791"),
  adam: px("36712860"),
  friends: u("photo-1582298538104-fe2e74c27f59"),
  friendsTable: u("photo-1681641095463-b4d3693a0ee3"),
  cafe: u("photo-1653762381632-2945469edb7b"),
  dinner: u("photo-1513279922550-250c2129b13a"),
  sunsetDate: u("photo-1627941433145-3ca08bb930f5"),
};

export const CITY_IMAGES = {
  BOM: u("photo-1653299311171-31939b3b84b0"),
  PNQ: u("photo-1716396635935-b7ba3d91a1cb"),
  DXB: u("photo-1652707228067-25672fa0b082"),
  AUH: u("photo-1651467606797-e1c660cf3fda"),
  LON: px("10288942"),
  NYC: u("photo-1586615398870-38fd272d4701"),
  DEFAULT: MARKETING_IMAGES.heroCity,
};
export const cityImage = (code) => CITY_IMAGES[code] || CITY_IMAGES.DEFAULT;

/** Semantic accents: gold = brand/Live, rose = Date, blue = Connect, sky = Discover. */
export const ACCENT = {
  gold: { chip: "bg-gold/[0.12] text-gold-deep", text: "text-gold-deep", bar: "bg-gold",
    border: "border-gold/25", hover: "hover:border-gold/50", active: "border-gold" },
  date: { chip: "bg-date-pale text-date-deep", text: "text-date-deep", bar: "bg-date",
    border: "border-date/35", hover: "hover:border-date/60", active: "border-date-deep/60" },
  connect: { chip: "bg-connect-pale text-connect-deep", text: "text-connect-deep", bar: "bg-connect",
    border: "border-connect/35", hover: "hover:border-connect/60", active: "border-connect-deep/60" },
  discover: { chip: "bg-discover-pale text-discover-deep", text: "text-discover-deep", bar: "bg-discover",
    border: "border-discover/40", hover: "hover:border-discover/70", active: "border-discover-deep/60" },
};

/** The four ways to experience Alexanders.life. */
export const MODES = [
  { id: "DATE", label: "Date", icon: Heart, path: "/discover?mode=DATE",
    line: "Find someone special.", accent: ACCENT.date },
  { id: "CONNECT", label: "Connect", icon: Handshake, path: "/discover?mode=CONNECT",
    line: "Make meaningful friendships.", accent: ACCENT.connect },
  { id: "DISCOVER", label: "Discover", icon: Compass, path: "/discover?mode=DISCOVER",
    line: "Meet interesting people and explore.", accent: ACCENT.discover },
  { id: "LIVE", label: "Live", icon: Crown, path: "/world",
    line: "Build your digital life together.", accent: ACCENT.gold },
];

export const LOOKING_FOR = [
  { value: "DATING", label: "Dating", emoji: "❤️" },
  { value: "FRIENDSHIP", label: "Friendship", emoji: "🤝" },
  { value: "MEETING_PEOPLE", label: "Meeting people", emoji: "🌎" },
  { value: "NETWORKING", label: "Networking", emoji: "💼" },
  { value: "ACTIVITIES", label: "Activity partners", emoji: "🎯" },
  { value: "TRAVEL", label: "Travel partners", emoji: "✈️" },
  { value: "SPORTS", label: "Sports partners", emoji: "🏏" },
  { value: "STUDY", label: "Study partners", emoji: "📚" },
  { value: "CREATIVE", label: "Creative partners", emoji: "🎨" },
  { value: "GAMING", label: "Gaming partners", emoji: "🎮" },
  { value: "EVENTS", label: "Event partners", emoji: "🎉" },
];
export const lookingForLabel = (v) => LOOKING_FOR.find((x) => x.value === v)?.label || v;
export const lookingForEmoji = (v) => LOOKING_FOR.find((x) => x.value === v)?.emoji || "•";

export const EXPERIENCE_EMOJI = {
  COFFEE: "☕", DINNER: "🍽", MOVIE: "🎬", MUSIC: "🎵", TRAVEL: "✈️", DRIVE: "🏎",
  CITY_EXPLORE: "🌆", DIGITAL_ACTIVITY: "🎮", EVENT: "🏟", CREATIVE: "🎨",
  SPORTS: "🏏", FITNESS: "💪", OUTDOOR: "⛰", LEARNING: "📚", SOCIAL: "🎉",
};

export const greeting = () => {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
};

/* Fictional AI-generated portraits for the marketing sample profiles. */
const SAMPLE_IMAGES = {
  r28: "/images/samples/r28.jpg",
  a26: "/images/samples/a26.jpg",
  m31: "/images/samples/m31.jpg",
  k24: "/images/samples/k24.jpg",
};

/** Illustrative marketing profiles (public website only — never real members). */
export const SAMPLE_PEOPLE = [
  { id: "Alexander_R_28", age: 28, city: "Mumbai, India", image: SAMPLE_IMAGES.r28,
    tags: ["Entrepreneur", "Travel", "Music", "Fitness"], looking: "❤️ Serious relationship",
    common: ["Travel", "Startups", "Football"] },
  { id: "Alexander_A_26", age: 26, city: "Pune, India", image: SAMPLE_IMAGES.a26,
    tags: ["Designer", "Coffee", "Books", "Hiking"], looking: "🤝 Friendship first",
    common: ["Books", "Coffee"] },
  { id: "Alexander_M_31", age: 31, city: "London, UK", image: SAMPLE_IMAGES.m31,
    tags: ["Photography", "Art", "Food", "Travel"], looking: "🌎 Meeting people",
    common: ["Photography", "Travel"] },
  { id: "Alexander_K_24", age: 24, city: "Dubai, UAE", image: SAMPLE_IMAGES.k24,
    tags: ["Tech", "Gaming", "Football", "Cars"], looking: "🎯 Activity partners",
    common: ["Football", "Gaming"] },
];
