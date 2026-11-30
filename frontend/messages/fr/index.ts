/**
 * All UI strings live here (§5.2.4 — i18n-ready). One file per area so the two devs never edit
 * the same file. To add English later: copy this folder to messages/en and switch on locale.
 */
import { common } from "./common";
import { contact } from "./contact";
import { documents } from "./documents";
import { espace } from "./espace";
import { events } from "./events";
import { publicPages } from "./public";
import { reports } from "./reports";

export const t = { common, public: publicPages, espace, reports, documents, events, contact };
