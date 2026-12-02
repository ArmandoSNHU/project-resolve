import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './styles.css';
import {bootIdentity} from './auth';
bootIdentity().then(identity => createRoot(document.getElementById('root')!).render(<React.StrictMode><App identity={identity}/></React.StrictMode>)).catch(()=>{document.getElementById('root')!.textContent='Sign-in initialization failed. Check service readiness and reload.';});
