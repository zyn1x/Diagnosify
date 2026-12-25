# Decisions

1. Use one browser origin to minimize cookie and CSRF complexity. Only the gateway binds to loopback.
2. Separate training, inference and patient records. Missing artifacts disable inference. No simulated clinical outputs.
3. Preserve the supplied dataset directory untouched. This workspace is inside OneDrive. Use Docker volumes for runtime data and avoid real patient information. Git ignore rules do not prevent sync.

4. Verification and reset have distinct token salts. Login, registration and recovery use a dedicated throttle counter. Ordinary session reads cannot consume the account limit.
5. Synthetic DDXPlus replay uses ten trusted feature rows, coefficient arrays and a checked class order. The complete-record model cannot support partial user evidence, so questions only improve documentation. No diagnosis is returned for patient input.
6. OCR is local, reviewed per line and limited to five names with an exact unit whitelist. Results remain patient-confirmed, never externally verified.
7. The assistant uses deterministic lexical vectors and constrained passage selection over approved public material. It cannot freely generate clinical responses or retrieve uploads. Two adapted NCI glossary entries seed the corpus.
8. The frontend uses an in-repo shadcn-style Button implementation with Radix Slot and Tailwind. TanStack Query replaces the need for a second global store.

The direct checker supersedes decision 5 for partial evidence. A separate masked model ranks simulated labels. It cannot consume measurements or free text. No mandatory preliminary page is shown. Django applies automatic warning rules before inference. Condition education remains separate from the general pharmacy directory.

The optional NHAMCS model predicts primary ED code groups. Do not pool the training rows or combine its scores with DDXPlus. The targets, populations and missingness mechanisms differ. See [NHAMCS](NHAMCS.md).
