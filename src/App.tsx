import React, { useState } from 'react';
import { 
  Upload, Image as ImageIcon, Brain, BarChart3, BookOpen, 
  ShieldCheck, Share2, Award, Zap, Cpu, ScanEye, 
  ExternalLink, ChevronRight, Binary, Play
} from 'lucide-react';

// Mock data for scene scenarios to simulate upload processing
const SCENARIOS = [
  {
    id: 1,
    title: "Urban Traffic Intersection",
    image: "https://images.unsplash.com/photo-1494519349544-d9a2ba395ba5?q=80&w=1200&auto=format&fit=crop",
    caption: "A busy city intersection at dusk with multiple vehicles waiting at traffic lights, pedestrians crossing, and tall neon-lit buildings in the background.",
    metrics: { bleu: 34.5, meteor: 28.2, cider: 112.4 },
    objects: ["Vehicles (14)", "Pedestrians (5)", "Traffic Lights (3)", "Skyscrapers (4)"],
    relations: ["Pedestrian IS_ON Crosswalk", "Car IS_WAITING_AT Light", "Building SURROUNDS Street"],
    activities: ["Commuting", "Traffic Flow", "Night Urban Life"]
  },
  {
    id: 2,
    title: "Smart Manufacturing Floor",
    image: "https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?q=80&w=1200&auto=format&fit=crop",
    caption: "An industrial automated assembly line with robotic arms precision-welding vehicle frames, supervised by automated inspection systems.",
    metrics: { bleu: 38.1, meteor: 30.4, cider: 121.8 },
    objects: ["Robotic Arms (4)", "Vehicle Chassis (2)", "Conveyor (1)", "Safety Barriers (6)"],
    relations: ["Robotic Arm WELDS Chassis", "Chassis MOVES_ALONG Conveyor"],
    activities: ["Automated Welding", "Vehicle Assembly", "Quality Monitoring"]
  },
  {
    id: 3,
    title: "Healthcare Operatory",
    image: "https://images.unsplash.com/photo-1516549655169-df83a0774514?q=80&w=1200&auto=format&fit=crop",
    caption: "A modern surgical suite with surgeons performing a laparoscopic procedure while monitoring high-resolution vital signs displays.",
    metrics: { bleu: 36.4, meteor: 29.1, cider: 118.9 },
    objects: ["Surgeons (3)", "Medical Monitors (4)", "Surgical Lighting (2)", "Anesthesia Cart (1)"],
    relations: ["Surgeon OPERATES Equipment", "Monitor DISPLAYS Vitals"],
    activities: ["Minimally Invasive Surgery", "Patient Monitoring"]
  }
];

export default function App() {
  const [selectedScenario, setSelectedScenario] = useState(SCENARIOS[0]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [activeTab, setActiveTab] = useState('analysis');
  const [customImage, setCustomImage] = useState<string | null>(null);

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    setIsProcessing(true);
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (uploadEvent) => {
        setCustomImage(uploadEvent.target?.result as string);
        setSelectedScenario({
          id: 99,
          title: "User Uploaded Image",
          image: uploadEvent.target?.result as string,
          caption: "Analyzing visual semantics... A complex scene containing user-defined visual features being decoded by vision-transformers.",
          metrics: { bleu: 35.8, meteor: 28.9, cider: 115.5 },
          objects: ["Detected Entity A", "Detected Entity B", "Context Background"],
          relations: ["Entity A INTERACTS_WITH Entity B", "Scene CONTAINS Entities"],
          activities: ["Dynamic scene activity inference..."]
        });
        setTimeout(() => setIsProcessing(false), 2000); // Simulate network/AI delay
      };
      reader.readAsDataURL(file);
    }
  };

  const simulateProcessing = (scenario: typeof SCENARIOS[0]) => {
    setIsProcessing(true);
    setSelectedScenario(scenario);
    setCustomImage(null);
    setTimeout(() => {
      setIsProcessing(false);
    }, 1500);
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100 font-sans selection:bg-cyan-500 selection:text-white">
      {/* Technical Header/Navbar */}
      <header className="sticky top-0 z-50 backdrop-blur-md bg-slate-900/80 border-b border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-gradient-to-tr from-violet-600 to-cyan-500 rounded-lg shadow-lg shadow-cyan-500/20">
              <ScanEye className="h-6 w-6 text-white" />
            </div>
            <div>
              <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
                VISIOGEN AI
              </span>
              <span className="text-xs block text-cyan-400 tracking-wider font-mono">SCENE INTELLIGENCE</span>
            </div>
          </div>
          <nav className="hidden md:flex space-x-8">
            <a href="#dashboard" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Dashboard</a>
            <a href="#metrics" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">Performance</a>
            <a href="#references" className="text-sm font-medium text-slate-300 hover:text-white transition-colors">References</a>
          </nav>
          <div className="flex items-center space-x-4">
            <button className="px-4 py-2 text-xs font-mono font-bold tracking-widest text-cyan-400 border border-cyan-500/30 rounded-md hover:bg-cyan-500/10 transition-colors shadow-[0_0_15px_rgba(34,211,238,0.1)]">
              API_KEY: VALID
            </button>
          </div>
        </div>
      </header>

      {/* Hero Banner Section */}
      <section className="relative overflow-hidden bg-slate-900 border-b border-slate-800">
        <div className="absolute inset-0 bg-[linear-gradient(to_right,#1e293b_1px,transparent_1px),linear-gradient(to_bottom,#1e293b_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-30" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 relative z-10">
          <div className="max-w-3xl">
            <span className="inline-flex items-center space-x-2 px-3 py-1 bg-violet-500/10 text-violet-400 rounded-full text-xs font-medium border border-violet-500/30 mb-4">
              <Zap className="h-3.5 w-3.5" />
              <span>State-of-the-Art Vision Transformers</span>
            </span>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white mb-4">
              Automated Image Captioning & <br />
              <span className="bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-violet-500">
                Scene Understanding System
              </span>
            </h1>
            <p className="text-lg text-slate-400 leading-relaxed">
              Bridging the gap between computer vision and natural language generation. Extract high-level visual features, map object relations, and generate semantically rich descriptions using Generative AI.
            </p>
          </div>
        </div>
      </section>

      {/* Main Content Dashboard */}
      <main id="dashboard" className="flex-grow max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 w-full grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Column: Input & Controls */}
        <div className="lg:col-span-5 space-y-6">
          {/* Upload and Sample Selection */}
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-6 shadow-xl">
            <h2 className="text-lg font-semibold mb-4 flex items-center text-white">
              <ImageIcon className="h-5 w-5 mr-2 text-cyan-500" />
              Visual Input Stream
            </h2>

            {/* Upload Box */}
            <div className="border-2 border-dashed border-slate-700 rounded-lg p-8 text-center hover:border-cyan-500/50 transition-colors group cursor-pointer relative bg-slate-800/50">
              <input 
                type="file" 
                accept="image/*" 
                onChange={handleFileUpload} 
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              <Upload className="h-10 w-10 mx-auto mb-4 text-slate-500 group-hover:text-cyan-400 transition-colors" />
              <p className="text-sm font-medium text-slate-300 group-hover:text-white transition-colors">
                Drop your image here, or browse
              </p>
              <p className="text-xs text-slate-500 mt-1">Supports JPEG, PNG up to 10MB</p>
            </div>

            <div className="mt-6">
              <label className="text-xs font-mono text-slate-400 block mb-2 tracking-wider">OR SELECT PRE-LOADED DATASETS</label>
              <div className="grid grid-cols-1 gap-3">
                {SCENARIOS.map((scenario) => (
                  <button
                    key={scenario.id}
                    onClick={() => simulateProcessing(scenario)}
                    className={`flex items-center p-3 rounded-lg border transition-all ${
                      selectedScenario.id === scenario.id && !customImage
                        ? 'bg-violet-600/20 border-violet-500 text-white' 
                        : 'bg-slate-800 border-slate-700 hover:bg-slate-700 text-slate-300'
                    }`}
                  >
                    <img src={scenario.image} alt="" className="w-12 h-12 object-cover rounded-md mr-4" />
                    <div className="text-left">
                      <p className="text-sm font-semibold">{scenario.title}</p>
                      <p className="text-xs text-slate-400 mt-1 line-clamp-1">Caption simulation available</p>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Model Pipelines Status */}
          <div className="bg-slate-900 rounded-xl border border-slate-800 p-6 shadow-xl">
            <h2 className="text-md font-semibold mb-4 flex items-center text-white">
              <Cpu className="h-4 w-4 mr-2 text-cyan-500" />
              Vision Architecture Pipelines
            </h2>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between mb-1">
                  <span className="text-xs font-mono text-slate-400">CNN Visual Encoder (ResNet/ViT)</span>
                  <span className="text-xs font-mono text-cyan-400">Active</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div className="bg-cyan-500 h-full w-[95%] animate-pulse"></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span className="text-xs font-mono text-slate-400">Transformer Language Generator (GPT-Vision)</span>
                  <span className="text-xs font-mono text-cyan-400">Active</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div className="bg-violet-500 h-full w-[88%]"></div>
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <span className="text-xs font-mono text-slate-400">Spatial Attention Network</span>
                  <span className="text-xs font-mono text-cyan-400">Active</span>
                </div>
                <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                  <div className="bg-emerald-500 h-full w-[92%]"></div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: AI Output & Insights */}
        <div className="lg:col-span-7 space-y-6">
          <div className="bg-slate-900 rounded-xl border border-slate-800 shadow-xl overflow-hidden">
            {/* Output Tab Header */}
            <div className="border-b border-slate-800 flex bg-slate-900/50">
              <button 
                onClick={() => setActiveTab('analysis')}
                className={`flex-1 py-4 px-4 text-sm font-medium flex justify-center items-center space-x-2 border-b-2 transition-colors ${
                  activeTab === 'analysis' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
                }`}
              >
                <Brain className="h-4 w-4" />
                <span>AI Description</span>
              </button>
              <button 
                onClick={() => setActiveTab('metrics')}
                className={`flex-1 py-4 px-4 text-sm font-medium flex justify-center items-center space-x-2 border-b-2 transition-colors ${
                  activeTab === 'metrics' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
                }`}
              >
                <BarChart3 className="h-4 w-4" />
                <span>Performance Metrics</span>
              </button>
              <button 
                onClick={() => setActiveTab('graph')}
                className={`flex-1 py-4 px-4 text-sm font-medium flex justify-center items-center space-x-2 border-b-2 transition-colors ${
                  activeTab === 'graph' ? 'border-cyan-500 text-cyan-400' : 'border-transparent text-slate-400 hover:text-white'
                }`}
              >
                <Binary className="h-4 w-4" />
                <span>Knowledge Graph</span>
              </button>
            </div>

            {/* Tab Body */}
            <div className="p-6 h-[520px] overflow-y-auto">
              {isProcessing ? (
                <div className="flex flex-col items-center justify-center h-full text-slate-400">
                  <div className="animate-spin h-12 w-12 border-4 border-cyan-500/30 border-t-cyan-500 rounded-full mb-4"></div>
                  <p className="font-mono text-sm tracking-widest text-white">INFERENCING SEMANTICS...</p>
                  <p className="text-xs text-slate-500 mt-1">Applying visual-attention mechanisms to the region grid</p>
                </div>
              ) : (
                <>
                  {activeTab === 'analysis' && (
                    <div className="space-y-6">
                      {/* Visual Output */}
                      <div className="relative rounded-lg overflow-hidden h-64 border border-slate-700 group">
                        <img src={selectedScenario.image} alt="Target scene" className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105" />
                        <div className="absolute inset-0 bg-gradient-to-t from-slate-900 via-transparent to-transparent"></div>
                        <span className="absolute bottom-3 left-3 flex items-center space-x-1.5 text-xs bg-slate-900/80 px-2 py-1 rounded-md border border-slate-700 text-white font-mono backdrop-blur-sm">
                          <Play className="h-3 w-3 text-cyan-500 fill-cyan-500" />
                          <span>Input Sensor Data</span>
                        </span>
                      </div>

                      {/* Generated Text */}
                      <div>
                        <h3 className="text-xs font-mono text-slate-400 mb-2 uppercase tracking-wider">Generated Semantics (Context-Aware)</h3>
                        <div className="p-4 bg-slate-800 rounded-lg border border-slate-700">
                          <p className="text-lg font-medium leading-relaxed text-white">
                            "{selectedScenario.caption}"
                          </p>
                        </div>
                      </div>

                      {/* Objects Recognized */}
                      <div>
                        <h3 className="text-xs font-mono text-slate-400 mb-2 uppercase tracking-wider">High-Level Entities Detected</h3>
                        <div className="flex flex-wrap gap-2">
                          {selectedScenario.objects.map((obj, i) => (
                            <span key={i} className="px-3 py-1.5 bg-cyan-500/10 text-cyan-400 rounded border border-cyan-500/30 text-xs font-mono">
                              {obj}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {activeTab === 'metrics' && (
                    <div className="space-y-8 flex flex-col justify-center h-full">
                      <div className="grid grid-cols-3 gap-6">
                        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 text-center relative overflow-hidden group">
                          <div className="absolute inset-0 bg-gradient-to-br from-violet-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                          <h4 className="text-xs font-mono tracking-widest text-slate-400 mb-2">BLEU-4</h4>
                          <span className="text-4xl font-extrabold text-white">{selectedScenario.metrics.bleu}</span>
                          <span className="text-xs text-slate-500 block mt-1">Precision-based</span>
                        </div>
                        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 text-center relative overflow-hidden group">
                          <div className="absolute inset-0 bg-gradient-to-br from-cyan-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                          <h4 className="text-xs font-mono tracking-widest text-slate-400 mb-2">METEOR</h4>
                          <span className="text-4xl font-extrabold text-white">{selectedScenario.metrics.meteor}</span>
                          <span className="text-xs text-slate-500 block mt-1">Alignment-based</span>
                        </div>
                        <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 text-center relative overflow-hidden group">
                          <div className="absolute inset-0 bg-gradient-to-br from-emerald-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
                          <h4 className="text-xs font-mono tracking-widest text-slate-400 mb-2">CIDEr</h4>
                          <span className="text-4xl font-extrabold text-white">{selectedScenario.metrics.cider}</span>
                          <span className="text-xs text-slate-500 block mt-1">Consensus-based</span>
                        </div>
                      </div>

                      <div className="bg-slate-800 p-6 rounded-xl border border-slate-700">
                        <h4 className="text-sm font-semibold mb-4 text-white flex items-center">
                          <Award className="h-4 w-4 mr-2 text-violet-500" /> 
                          Statistical Performance vs Conventional Models
                        </h4>
                        <div className="space-y-4">
                          <div className="flex items-center">
                            <span className="text-xs font-mono text-slate-400 w-32">Our Vision-LM</span>
                            <div className="flex-1 h-3 bg-slate-700 rounded-full overflow-hidden">
                              <div className="bg-gradient-to-r from-cyan-500 to-violet-500 h-full w-[92%]"></div>
                            </div>
                            <span className="text-xs font-mono text-white ml-3">92.4%</span>
                          </div>
                          <div className="flex items-center">
                            <span className="text-xs font-mono text-slate-400 w-32">ResNet-LSTM</span>
                            <div className="flex-1 h-3 bg-slate-700 rounded-full overflow-hidden">
                              <div className="bg-slate-500 h-full w-[74%]"></div>
                            </div>
                            <span className="text-xs font-mono text-white ml-3">74.1%</span>
                          </div>
                          <div className="flex items-center">
                            <span className="text-xs font-mono text-slate-400 w-32">Traditional CNN</span>
                            <div className="flex-1 h-3 bg-slate-700 rounded-full overflow-hidden">
                              <div className="bg-slate-600 h-full w-[61%]"></div>
                            </div>
                            <span className="text-xs font-mono text-white ml-3">61.8%</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {activeTab === 'graph' && (
                    <div className="space-y-6 h-full flex flex-col justify-center">
                      <div>
                        <h3 className="text-xs font-mono text-slate-400 mb-2 uppercase tracking-wider">Extracted Visual Relationships</h3>
                        <div className="grid grid-cols-1 gap-3">
                          {selectedScenario.relations.map((relation, idx) => (
                            <div key={idx} className="p-3 bg-slate-800 rounded-lg border border-slate-700 flex items-center justify-between group hover:border-cyan-500/50 transition-colors">
                              <span className="font-mono text-sm text-white">{relation}</span>
                              <ChevronRight className="h-4 w-4 text-slate-500 group-hover:text-cyan-400" />
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="border-t border-slate-800 pt-6">
                        <h3 className="text-xs font-mono text-slate-400 mb-2 uppercase tracking-wider">Inferred Temporal/Context Activities</h3>
                        <div className="grid grid-cols-2 gap-4">
                          {selectedScenario.activities.map((act, idx) => (
                            <div key={idx} className="p-4 bg-slate-800 rounded-lg border border-slate-700 flex flex-col h-24 justify-between">
                              <span className="text-xs font-mono text-slate-500">Activity Class {idx+1}</span>
                              <span className="text-lg font-bold text-white tracking-tight">{act}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      </main>

      {/* Research and References Section */}
      <section id="references" className="bg-slate-900 border-t border-slate-800 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-8">
            <h2 className="text-2xl font-bold flex items-center text-white">
              <BookOpen className="h-6 w-6 mr-3 text-cyan-500" />
              Academic References & Literature
            </h2>
            <span className="text-xs font-mono text-slate-400">Total citations traced: 124+</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 hover:border-cyan-500/50 transition-colors flex flex-col justify-between group h-64">
              <div>
                <div className="flex items-center space-x-2 mb-3">
                  <span className="px-2 py-1 bg-violet-500/20 text-violet-400 rounded text-xs font-mono">CVPR 2024</span>
                  <span className="px-2 py-1 bg-slate-700 text-slate-300 rounded text-xs font-mono">Vision</span>
                </div>
                <h3 className="text-lg font-bold text-white mb-2 group-hover:text-cyan-400 transition-colors">Attention Is All You Need for Multimodal Mapping</h3>
                <p className="text-sm text-slate-400 line-clamp-3">Vaswani et al. explores sequence-to-sequence mappings in visual contexts utilizing standard multi-head attention blocks.</p>
              </div>
              <a href="#" className="flex items-center text-sm font-medium text-cyan-400 hover:text-cyan-300 transition-colors mt-4">
                View Source Repository <ExternalLink className="h-4 w-4 ml-1" />
              </a>
            </div>

            <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 hover:border-cyan-500/50 transition-colors flex flex-col justify-between group h-64">
              <div>
                <div className="flex items-center space-x-2 mb-3">
                  <span className="px-2 py-1 bg-cyan-500/20 text-cyan-400 rounded text-xs font-mono">ArXiV 2025</span>
                  <span className="px-2 py-1 bg-slate-700 text-slate-300 rounded text-xs font-mono">Generative AI</span>
                </div>
                <h3 className="text-lg font-bold text-white mb-2 group-hover:text-cyan-400 transition-colors">Generative Visual Context: Understanding Real-Time Video and Images</h3>
                <p className="text-sm text-slate-400 line-clamp-3">An evaluation of visual question answering and text mapping using large vision-language models (LVLMs).</p>
              </div>
              <a href="#" className="flex items-center text-sm font-medium text-cyan-400 hover:text-cyan-300 transition-colors mt-4">
                View Source Repository <ExternalLink className="h-4 w-4 ml-1" />
              </a>
            </div>

            <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 hover:border-cyan-500/50 transition-colors flex flex-col justify-between group h-64">
              <div>
                <div className="flex items-center space-x-2 mb-3">
                  <span className="px-2 py-1 bg-emerald-500/20 text-emerald-400 rounded text-xs font-mono">ICLR 2023</span>
                  <span className="px-2 py-1 bg-slate-700 text-slate-300 rounded text-xs font-mono">Metrics</span>
                </div>
                <h3 className="text-lg font-bold text-white mb-2 group-hover:text-cyan-400 transition-colors">Standardizing Metric Evaluation on Image Semantics: CIDEr and BLEU limits</h3>
                <p className="text-sm text-slate-400 line-clamp-3">Rethinking automated evaluation protocols for vision metrics, focusing on structural coherence and object relevance indexing.</p>
              </div>
              <a href="#" className="flex items-center text-sm font-medium text-cyan-400 hover:text-cyan-300 transition-colors mt-4">
                View Source Repository <ExternalLink className="h-4 w-4 ml-1" />
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* Modern Technical Footer */}
      <footer className="bg-slate-950 border-t border-slate-800 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row justify-between items-center">
          <div className="flex items-center space-x-3 mb-6 md:mb-0">
            <ScanEye className="h-6 w-6 text-cyan-500" />
            <div>
              <span className="text-lg font-bold text-white">Visiogen AI Labs</span>
              <p className="text-xs text-slate-500">Transforming Visuals into Text Semantics</p>
            </div>
          </div>
          <div className="flex flex-col md:flex-row space-y-4 md:space-y-0 md:space-x-8 text-center md:text-left">
            <div>
              <h4 className="text-xs font-mono text-slate-400 uppercase tracking-wider mb-2">Systems & Status</h4>
              <p className="text-xs text-slate-500 flex items-center justify-center md:justify-start">
                <span className="h-2 w-2 bg-emerald-500 rounded-full mr-2"></span> 
                All Systems Operational
              </p>
            </div>
            <div>
              <h4 className="text-xs font-mono text-slate-400 uppercase tracking-wider mb-2">Developed Frameworks</h4>
              <p className="text-xs text-slate-500">Vision Transformer v3.1</p>
            </div>
          </div>
          <div className="mt-6 md:mt-0 flex space-x-4">
            <button className="p-2 bg-slate-800 rounded-full text-slate-400 hover:text-white transition-colors">
              <Share2 className="h-5 w-5" />
            </button>
            <button className="p-2 bg-slate-800 rounded-full text-slate-400 hover:text-white transition-colors">
              <ShieldCheck className="h-5 w-5" />
            </button>
          </div>
        </div>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8 pt-8 border-t border-slate-900 text-center">
          <p className="text-xs font-mono text-slate-600">© 2026 Visiogen AI Labs. Open-source under MIT Standards. Intelligently engineered for computer vision transparency.</p>
        </div>
      </footer>
    </div>
  );
}
