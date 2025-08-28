'use client';

import React, { useState, useRef, useEffect } from 'react';
import { QaAnswer, Citation, Clause } from '@/lib/types';
import { qaApi, clausesApi } from '@/lib/api';
import DisclaimerBanner from './DisclaimerBanner';
import {
  PaperAirplaneIcon,
  StopIcon,
  ChatBubbleLeftRightIcon,
  DocumentTextIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';

interface QaAnswerPanelProps {
  workspaceId: string;
  onCitationClick?: (citation: Citation) => void;
  className?: string;
}

interface StreamingToken {
  token: string;
  finished: boolean;
  citations?: Citation[];
}

export default function QaAnswerPanel({
  workspaceId,
  onCitationClick,
  className = ''
}: QaAnswerPanelProps) {
  const [question, setQuestion] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentAnswer, setCurrentAnswer] = useState('');
  const [citations, setCitations] = useState<Citation[]>([]);
  const [conversation, setConversation] = useState<Array<{
    question: string;
    answer: string;
    citations: Citation[];
    timestamp: Date;
  }>>([]);
  const [error, setError] = useState<string | null>(null);
  const [hoveredCitation, setHoveredCitation] = useState<Citation | null>(null);
  const [citationPreview, setCitationPreview] = useState<Clause | null>(null);

  const streamingRef = useRef<EventSource | null>(null);
  const answerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Auto-scroll to bottom when answer updates
    if (answerRef.current) {
      answerRef.current.scrollTop = answerRef.current.scrollHeight;
    }
  }, [currentAnswer]);

  const startStreaming = (sessionId: string) => {
    setIsStreaming(true);
    setCurrentAnswer('');
    setCitations([]);

    try {
      const eventSource = qaApi.streamAnswer(sessionId);

      eventSource.onmessage = (event) => {
        const data: StreamingToken = JSON.parse(event.data);

        if (data.finished) {
          setIsStreaming(false);
          setCitations(data.citations || []);
          eventSource.close();
        } else {
          setCurrentAnswer(prev => prev + data.token);
        }
      };

      eventSource.onerror = (error) => {
        console.error('Streaming error:', error);
        setIsStreaming(false);
        setError('Error receiving streaming response');
        eventSource.close();
      };

      streamingRef.current = eventSource;
    } catch (err) {
      setError('Failed to start streaming');
      setIsStreaming(false);
    }
  };

  const stopStreaming = () => {
    if (streamingRef.current) {
      streamingRef.current.close();
      streamingRef.current = null;
    }
    setIsStreaming(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!question.trim() || isLoading || isStreaming) return;

    const currentQuestion = question.trim();
    setQuestion('');
    setIsLoading(true);
    setError(null);

    try {
      // Ask question
      const response = await qaApi.askQuestion({
        question: currentQuestion,
        workspace_id: workspaceId,
      });

      // Start streaming the answer
      startStreaming(response.session_id);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit question');
      setIsLoading(false);
    }
  };

  const handleCitationHover = async (citation: Citation) => {
    setHoveredCitation(citation);

    // Load clause preview if not already loaded
    if (!citationPreview || citationPreview.id !== citation.clause_id) {
      try {
        // This would need to be implemented in the API
        // For now, we'll show basic citation info
        setCitationPreview(null);
      } catch (err) {
        console.error('Failed to load citation preview:', err);
      }
    }
  };

  const renderAnswerWithCitations = (answer: string, answerCitations: Citation[]) => {
    if (!answer || answerCitations.length === 0) {
      return <p className="text-gray-800">{answer}</p>;
    }

    // Simple approach: highlight citation references in the text
    // In a real implementation, you'd parse citation markers from the answer
    const parts = answer.split(/(\[citation:\d+\])/);

    return (
      <div className="text-gray-800 leading-relaxed">
        {parts.map((part, index) => {
          const citationMatch = part.match(/\[citation:(\d+)\]/);
          if (citationMatch) {
            const citationIndex = parseInt(citationMatch[1]) - 1;
            const citation = answerCitations[citationIndex];

            if (citation) {
              return (
                <button
                  key={index}
                  onClick={() => onCitationClick?.(citation)}
                  onMouseEnter={() => handleCitationHover(citation)}
                  onMouseLeave={() => setHoveredCitation(null)}
                  className="inline-flex items-center px-2 py-1 mx-1 text-xs bg-blue-100 text-blue-800 rounded-full hover:bg-blue-200 transition-colors"
                >
                  <DocumentTextIcon className="w-3 h-3 mr-1" />
                  {citationIndex + 1}
                </button>
              );
            }
          }

          return <span key={index}>{part}</span>;
        })}
      </div>
    );
  };

  const renderCitationPreview = () => {
    if (!hoveredCitation) return null;

    return (
      <div className="absolute z-10 w-96 p-4 bg-white border border-gray-200 rounded-lg shadow-lg">
        <div className="text-sm">
          <div className="font-medium text-gray-900 mb-2">
            Clause {hoveredCitation.clause_id.slice(-8)}
          </div>
          <div className="text-gray-600 mb-2">
            Relevance: {(hoveredCitation.relevance_score * 100).toFixed(1)}%
          </div>
          {citationPreview ? (
            <div className="text-xs text-gray-800">
              {citationPreview.content.length > 200
                ? `${citationPreview.content.substring(0, 200)}...`
                : citationPreview.content
              }
            </div>
          ) : (
            <div className="text-xs text-gray-500 italic">
              Loading clause preview...
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className={`bg-white rounded-lg shadow ${className}`}>
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200">
        <div className="flex items-center">
          <ChatBubbleLeftRightIcon className="w-6 h-6 text-blue-600 mr-2" />
          <h2 className="text-xl font-semibold text-gray-900">Ask Questions</h2>
        </div>
        <p className="mt-1 text-sm text-gray-600">
          Get answers about AI regulations with citations to specific clauses
        </p>

        {/* Disclaimer for QA responses */}
        <div className="mt-3">
          <DisclaimerBanner variant="inline" className="text-xs" />
        </div>
      </div>

      {/* Conversation History */}
      <div className="max-h-96 overflow-y-auto p-6 space-y-6">
        {conversation.map((item, index) => (
          <div key={index} className="space-y-4">
            {/* Question */}
            <div className="flex justify-end">
              <div className="max-w-md bg-blue-600 text-white rounded-lg px-4 py-2">
                <p className="text-sm">{item.question}</p>
              </div>
            </div>

            {/* Answer */}
            <div className="flex justify-start">
              <div className="max-w-2xl bg-gray-100 rounded-lg px-4 py-3">
                <div className="text-sm text-gray-800 mb-2">
                  {renderAnswerWithCitations(item.answer, item.citations)}
                </div>

                {/* Citations */}
                {item.citations.length > 0 && (
                  <div className="mt-3 pt-3 border-t border-gray-200">
                    <div className="text-xs text-gray-600 mb-2">Sources:</div>
                    <div className="space-y-1">
                      {item.citations.map((citation, citationIndex) => (
                        <button
                          key={citationIndex}
                          onClick={() => onCitationClick?.(citation)}
                          className="block w-full text-left text-xs text-blue-600 hover:text-blue-800 hover:bg-blue-50 px-2 py-1 rounded"
                        >
                          Clause {citation.clause_id.slice(-8)} • {(citation.relevance_score * 100).toFixed(1)}% relevant
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}

        {/* Current Answer */}
        {(isStreaming || currentAnswer) && (
          <div className="flex justify-start">
            <div className="max-w-2xl bg-gray-100 rounded-lg px-4 py-3">
              <div ref={answerRef} className="text-sm text-gray-800 mb-2 max-h-32 overflow-y-auto">
                {currentAnswer || 'Thinking...'}
                {isStreaming && <span className="animate-pulse">▊</span>}
              </div>

              {/* Current Citations */}
              {citations.length > 0 && (
                <div className="mt-3 pt-3 border-t border-gray-200">
                  <div className="text-xs text-gray-600 mb-2">Sources:</div>
                  <div className="space-y-1">
                    {citations.map((citation, citationIndex) => (
                      <button
                        key={citationIndex}
                        onClick={() => onCitationClick?.(citation)}
                        className="block w-full text-left text-xs text-blue-600 hover:text-blue-800 hover:bg-blue-50 px-2 py-1 rounded"
                      >
                        Clause {citation.clause_id.slice(-8)} • {(citation.relevance_score * 100).toFixed(1)}% relevant
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="flex items-center p-4 bg-red-50 border border-red-200 rounded-lg">
            <ExclamationTriangleIcon className="w-5 h-5 text-red-500 mr-2" />
            <p className="text-sm text-red-800">{error}</p>
          </div>
        )}
      </div>

      {/* Citation Preview Tooltip */}
      {hoveredCitation && (
        <div className="fixed inset-0 z-50 pointer-events-none">
          <div className="absolute" style={{
            left: '50%',
            top: '50%',
            transform: 'translate(-50%, -50%)'
          }}>
            {renderCitationPreview()}
          </div>
        </div>
      )}

      {/* Input Form */}
      <div className="px-6 py-4 border-t border-gray-200">
        <form onSubmit={handleSubmit} className="flex space-x-2">
          <div className="flex-1">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about AI regulations..."
              disabled={isLoading || isStreaming}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
            />
          </div>

          <button
            type="submit"
            disabled={!question.trim() || isLoading || isStreaming}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center"
          >
            {isStreaming ? (
              <>
                <StopIcon className="w-4 h-4 mr-2" />
                Stop
              </>
            ) : (
              <>
                <PaperAirplaneIcon className="w-4 h-4 mr-2" />
                Ask
              </>
            )}
          </button>
        </form>

        <p className="mt-2 text-xs text-gray-500">
          Questions are answered using AI with citations to specific regulatory clauses
        </p>
      </div>
    </div>
  );
}
