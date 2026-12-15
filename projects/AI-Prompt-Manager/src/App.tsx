import { useEffect, useState } from 'react';
import {
  BarChart3,
  Blocks,
  Bot,
  Edit3,
  FileCode2,
  GitBranch,
  LayoutDashboard,
  LayoutTemplate,
  Moon,
  Settings,
  Sun,
  Trash2,
} from 'lucide-react';
import { api } from './api/client.ts';
import type { AiModelProfile, Category, PromptKind } from '../shared/types.ts';
import { DashboardPage } from './pages/DashboardPage.tsx';
import { PromptLibraryPage } from './pages/PromptLibraryPage.tsx';
import { TemplateCenterPage } from './pages/TemplateCenterPage.tsx';
import { PromptEditorPage } from './pages/PromptEditorPage.tsx';
import { AssemblerPage } from './pages/AssemblerPage.tsx';
import { VersionHistoryPage } from './pages/VersionHistoryPage.tsx';
import { ModelAdaptationPage } from './pages/ModelAdaptationPage.tsx';
import { EvaluationPage } from './pages/EvaluationPage.tsx';
import { TrashPage } from './pages/TrashPage.tsx';
import { SettingsPage } from './pages/SettingsPage.tsx';

type NavTab =
  | 'dashboard'
  | 'library'
  | 'templates'
  | 'editor'
  | 'assembler'
  | 'versions'
  | 'models'
  | 'evaluations'
  | 'trash'
  | 'settings';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'dashboard', label: '全局仪表盘', icon: LayoutDashboard },
  { id: 'library', label: '提示词库', icon: FileCode2 },
  { id: 'templates', label: '模板中心', icon: LayoutTemplate },
  { id: 'editor', label: '提示词编辑器', icon: Edit3 },
  { id: 'assembler', label: '模块化组装器', icon: Blocks },
  { id: 'versions', label: '版本历史', icon: GitBranch },
  { id: 'models', label: '模型适配管理', icon: Bot },
  { id: 'evaluations', label: '效果评估', icon: BarChart3 },
  { id: 'trash', label: '回收站', icon: Trash2 },
  { id: 'settings', label: '系统设置', icon: Settings },
];

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [editingPromptId, setEditingPromptId] = useState<string | null>(null);
  const [editorDefaultKind, setEditorDefaultKind] = useState<PromptKind>('prompt');
  const [selectedTemplateId, setSelectedTemplateId] = useState<string | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [models, setModels] = useState<AiModelProfile[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    return (localStorage.getItem('apm-theme') as 'light' | 'dark') || 'dark';
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
    localStorage.setItem('apm-theme', theme);
  }, [theme]);

  const refreshMetadata = () => {
    api.listCategories().then(setCategories).catch(() => {});
    api.listModels().then(setModels).catch(() => {});
  };

  useEffect(() => {
    refreshMetadata();
  }, []);

  const notify = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3200);
  };

  const openEditor = (id: string | null, kind: PromptKind = 'prompt') => {
    setEditingPromptId(id);
    setEditorDefaultKind(kind);
    setActiveTab('editor');
  };

  const openTemplate = (id: string) => {
    setSelectedTemplateId(id);
    setActiveTab('templates');
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Sidebar */}
      <aside className="w-60 shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col">
        <div className="p-4 border-b border-slate-200 dark:border-slate-800">
          <div className="font-bold text-base tracking-tight text-indigo-600 dark:text-indigo-400">
            AI Prompt Manager
          </div>
          <div className="text-[11px] text-slate-500 mt-0.5">AI 提示词管理中心 · V0.1.0</div>
        </div>

        <nav className="flex-1 p-2.5 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition ${
                  active
                    ? 'bg-indigo-600 text-white font-medium shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500">
          <span>本地 SQLite 模式</span>
          <button
            onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            title="切换深浅主题"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-indigo-500" />}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        {activeTab === 'dashboard' && (
          <DashboardPage
            onOpenPrompt={(id) => openEditor(id)}
            onUseTemplate={(id) => openTemplate(id)}
            onNavigate={(tab) => setActiveTab(tab as NavTab)}
          />
        )}
        {activeTab === 'library' && (
          <PromptLibraryPage
            categories={categories}
            onEditPrompt={(id) => openEditor(id)}
            onNewPrompt={() => openEditor(null, 'prompt')}
            onNotify={notify}
          />
        )}
        {activeTab === 'templates' && (
          <TemplateCenterPage
            categories={categories}
            initialTemplateId={selectedTemplateId}
            onEditTemplate={(id) => openEditor(id, 'template')}
            onNewTemplate={() => openEditor(null, 'template')}
            onCreatedPrompt={(id) => openEditor(id, 'prompt')}
            onNotify={notify}
          />
        )}
        {activeTab === 'editor' && (
          <PromptEditorPage
            promptId={editingPromptId}
            defaultKind={editorDefaultKind}
            categories={categories}
            models={models}
            onSaved={(saved) => setEditingPromptId(saved.id)}
            onNotify={notify}
          />
        )}
        {activeTab === 'assembler' && (
          <AssemblerPage onSavedPrompt={(id) => openEditor(id)} onNotify={notify} />
        )}
        {activeTab === 'versions' && <VersionHistoryPage onNotify={notify} />}
        {activeTab === 'models' && <ModelAdaptationPage onNotify={notify} />}
        {activeTab === 'evaluations' && <EvaluationPage models={models} onNotify={notify} />}
        {activeTab === 'trash' && <TrashPage onNotify={notify} />}
        {activeTab === 'settings' && (
          <SettingsPage
            theme={theme}
            onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            categories={categories}
            onRefreshCategories={refreshMetadata}
            onNotify={notify}
          />
        )}
      </main>

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-slate-900 dark:bg-indigo-600 text-white text-xs font-medium shadow-lg">
          {toast}
        </div>
      )}
    </div>
  );
}

export default App;
