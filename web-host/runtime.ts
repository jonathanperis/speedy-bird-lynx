// The Lynx web runtime: defines <lynx-view> and only the built-in elements the game uses
// (<view>, <image>, <text>, and wrapper), leaving heavy unused elements like XMarkdown out
// of the bundle. The standalone page imports it; the website loads this entry as its own
// script (see docs/src/lib/lynx-runtime.ts).
import '@lynx-js/web-core/client';
import '@lynx-js/web-elements/LynxWrapper';
import '@lynx-js/web-elements/XView';
import '@lynx-js/web-elements/XImage';
import '@lynx-js/web-elements/XText';
import '@lynx-js/web-elements/index.css';
