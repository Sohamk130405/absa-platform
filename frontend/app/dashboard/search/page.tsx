"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Search, SlidersHorizontal } from "lucide-react";
import { cn, formatAmount, formatDate, scoreToRiskLevel, riskColors } from "@/lib/utils";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [results] = useState<any[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setIsSearching(true);
    setTimeout(() => setIsSearching(false), 800);
  };

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold tracking-tight">Search</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Search transactions, accounts, and investigations in natural language.
        </p>
      </div>

      {/* Search bar */}
      <form onSubmit={handleSearch} className="relative mb-8">
        <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder='Try: "Show all UPI transactions above ₹1L" or "HDFC account suspicious transfers"'
          className="w-full pl-12 pr-16 py-4 rounded-xl bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary/50 focus:border-primary transition-colors"
        />
        <button
          type="submit"
          disabled={isSearching || !query.trim()}
          className="absolute right-3 top-1/2 -translate-y-1/2 px-3 py-1.5 rounded-lg bg-primary text-primary-foreground text-xs font-medium hover:bg-primary/90 disabled:opacity-50 transition-all"
        >
          {isSearching ? "…" : "Search"}
        </button>
      </form>

      {/* Suggestions */}
      {!query && (
        <div>
          <p className="text-xs text-muted-foreground mb-3 font-medium uppercase tracking-wider">Example queries</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {[
              "All CASH transactions above ₹50,000",
              "Transactions flagged as structuring",
              "Accounts with rapid fund movement",
              "Round-number transactions last 30 days",
              "High-risk counterparties",
              "Transactions between midnight and 5 AM",
            ].map((suggestion) => (
              <button
                key={suggestion}
                onClick={() => setQuery(suggestion)}
                className="text-left px-4 py-3 rounded-lg glass text-sm text-muted-foreground hover:text-foreground hover:border-primary/30 transition-all"
              >
                "{suggestion}"
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Results */}
      <AnimatePresence>
        {query && !isSearching && results.length === 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12 text-muted-foreground text-sm"
          >
            <Search className="h-8 w-8 mx-auto mb-3 opacity-40" />
            <p>No results found for "{query}"</p>
            <p className="text-xs mt-1">Try different keywords or check spelling.</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
