import LogInteractionForm from "./components/LogInteractionForm";
import AIAssistant from "./components/AIAssistant";

export default function App() {
  return (
    <div className="min-h-screen p-6">
      <h1 className="text-xl font-semibold mb-5">Log HCP Interaction</h1>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 max-w-7xl">
        <div className="lg:col-span-2">
          <LogInteractionForm />
        </div>
        <div>
          <AIAssistant />
        </div>
      </div>
    </div>
  );
}
