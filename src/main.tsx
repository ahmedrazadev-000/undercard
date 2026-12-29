import { createRoot } from 'react-dom/client';
import '@fontsource/saira-extra-condensed/latin-500.css'; import '@fontsource/saira-extra-condensed/latin-700.css'; import '@fontsource/saira-extra-condensed/latin-800.css'; import '@fontsource/saira/latin-400.css'; import '@fontsource/saira/latin-600.css';
import './ui/style.css'; import './ui/loading.css'; import './ui/story.css'; import './ui/phone.css'; import { App } from './ui/App';
createRoot(document.getElementById('root')!).render(<App />);

// A resting pointer must not choose anything when a new screen slides under it: only real movement counts.
addEventListener('mousemove', x => { if (!x.movementX && !x.movementY) x.stopPropagation(); }, true);
