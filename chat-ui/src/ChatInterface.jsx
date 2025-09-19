import React, { useState } from 'react';
import { Search, Plus, MessageSquare, BookOpen, Code2, Bot, Folder, FileText, Settings, Mic, Send } from 'lucide-react';

const ChatInterface = () => {
  const [activeChat, setActiveChat] = useState('App AI');
  const [message, setMessage] = useState('');

  const sidebarItems = [
    { icon: MessageSquare, label: 'New chat', type: 'action' },
    
   
  ];

  const experts = [
    ];

  const projects = [
  ];

  const recentChats = [
    'Expliquer cahier des charges',
    'Improving communication skills',
  ];

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <div className="w-64 bg-white border-r border-gray-200 flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-gray-100">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-black rounded-lg flex items-center justify-center">
              <div className="w-6 h-6 bg-white rounded-full"></div>
            </div>
            <span className="font-medium text-gray-900">App AI</span>
          </div>
        </div>

        {/* Main navigation */}
        <div className="flex-1 p-3">
          <div className="space-y-1">
            {sidebarItems.map((item, index) => (
              <button
                key={index}
                className="w-full flex items-center gap-3 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <item.icon size={18} />
                <span>{item.label}</span>
              </button>
            ))}
          </div>

          {/* Experts section */}
          <div className="mt-8">
            <div className="space-y-1">
              {experts.map((expert, index) => (
                <button
                  key={index}
                  className="w-full flex items-center gap-3 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <span className="text-lg">{expert.avatar}</span>
                  <span className="truncate">{expert.name}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Projects section */}
          <div className="mt-8">
            <div className="space-y-1">
              {projects.map((project, index) => (
                <button
                  key={index}
                  className="w-full flex items-center gap-3 px-3 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <project.icon size={16} />
                  <span className="truncate">{project.name}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Recent chats */}
          <div className="mt-8">
            <h3 className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-3 px-3">
              Chats
            </h3>
            <div className="space-y-1">
              {recentChats.map((chat, index) => (
                <button
                  key={index}
                  className="w-full text-left px-3 py-2 text-sm text-gray-600 hover:bg-gray-100 rounded-lg transition-colors truncate"
                >
                  {chat}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="bg-white border-b border-gray-200 px-6 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-lg font-medium text-gray-900">{activeChat}</h1>
            <div className="flex items-center gap-2">
              <button className="p-2 hover:bg-gray-100 rounded-lg transition-colors">
                <Settings size={20} className="text-gray-500" />
              </button>
            </div>
          </div>
        </div>

        {/* Chat area */}
        <div className="flex-1 flex flex-col items-center justify-center px-6">
          <div className="max-w-2xl w-full">
            <h2 className="text-3xl font-light text-gray-700 text-center mb-12">
              How can I help, Sasha?
            </h2>

            {/* Input area */}
            <div className="relative">
              <div className="flex items-center bg-white border border-gray-300 rounded-2xl shadow-sm hover:shadow-md transition-shadow">
                <button className="p-4 hover:bg-gray-50 rounded-l-2xl transition-colors">
                  <Plus size={20} className="text-gray-400" />
                </button>
                
                <input
                  type="text"
                  placeholder="Ask anything"
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  className="flex-1 px-4 py-4 bg-transparent border-none outline-none text-gray-900 placeholder-gray-500"
                />
                
                <div className="flex items-center pr-2">
                  <button className="p-2 hover:bg-gray-50 rounded-lg transition-colors mr-2">
                    <Mic size={20} className="text-gray-400" />
                  </button>
                  
                  <button className="p-2 hover:bg-gray-50 rounded-lg transition-colors">
                    <div className="w-6 h-6 bg-gray-300 rounded flex items-center justify-center">
                      <div className="w-3 h-3 border-2 border-gray-600 rounded-sm"></div>
                    </div>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;