import React from 'react';

interface DisclaimerBannerProps {
  variant?: 'banner' | 'footer' | 'inline';
  className?: string;
}

export const DisclaimerBanner: React.FC<DisclaimerBannerProps> = ({
  variant = 'banner',
  className = '',
}) => {
  const baseClasses = 'text-xs text-gray-500 bg-yellow-50 border border-yellow-200 rounded p-3';

  const disclaimerText = (
    <>
      <strong>Legal Disclaimer:</strong> The information provided by AI Policy Analyzer is for
      general informational purposes only and does not constitute legal advice. This tool should
      not be used as a substitute for professional legal counsel. Users should consult with
      qualified legal professionals for advice specific to their situation. AI Policy Analyzer
      makes no warranties or representations regarding the accuracy, completeness, or reliability
      of the information provided.
    </>
  );

  if (variant === 'footer') {
    return (
      <footer className={`mt-8 pt-4 border-t border-gray-200 ${className}`}>
        <div className="max-w-4xl mx-auto">
          <p className="text-xs text-gray-500 text-center">
            {disclaimerText}
          </p>
          <p className="text-xs text-gray-400 text-center mt-2">
            © 2024 AI Policy Analyzer. All rights reserved.
          </p>
        </div>
      </footer>
    );
  }

  if (variant === 'inline') {
    return (
      <div className={`text-xs text-gray-500 italic ${className}`}>
        <p>{disclaimerText}</p>
      </div>
    );
  }

  // Default banner variant
  return (
    <div className={`${baseClasses} ${className}`}>
      <div className="flex items-start">
        <svg
          className="w-4 h-4 text-yellow-600 mt-0.5 mr-2 flex-shrink-0"
          fill="currentColor"
          viewBox="0 0 20 20"
        >
          <path
            fillRule="evenodd"
            d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
        <div>
          {disclaimerText}
        </div>
      </div>
    </div>
  );
};

export default DisclaimerBanner;
