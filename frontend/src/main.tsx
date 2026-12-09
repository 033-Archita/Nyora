import { Component, type ErrorInfo, type ReactNode } from 'react';
import '@fontsource-variable/fraunces';
import '@fontsource/instrument-sans/400.css';
import '@fontsource/instrument-sans/600.css';
import '@fontsource/newsreader/400.css';
import { createRoot } from 'react-dom/client'; import { QueryClient,QueryClientProvider } from '@tanstack/react-query'; import { BrowserRouter } from 'react-router-dom'; import App from './App'; import './style.css';
const redirect=sessionStorage.getItem('nyora-redirect');if(redirect){sessionStorage.removeItem('nyora-redirect');history.replaceState(null,'',redirect)}

// Keep runtime rendering errors visible to users instead of leaving a blank screen.
class AppErrorBoundary extends Component<{children:ReactNode},{failed:boolean}> {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  componentDidCatch(error:Error,info:ErrorInfo){console.error('Nyora page failed to render',error,info.componentStack);}
  render(){return this.state.failed?<main role="alert"><h1>This page could not be displayed</h1><p>Reload the page. If the problem continues, open another page and try again.</p><button onClick={()=>window.location.reload()}>Reload page</button></main>:this.props.children;}
}

const queryClient=new QueryClient();
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={queryClient}><BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, '') || '/'}><AppErrorBoundary><App/></AppErrorBoundary></BrowserRouter></QueryClientProvider>);
