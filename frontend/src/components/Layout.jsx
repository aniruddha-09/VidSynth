import { useState } from "react";
import { Outlet, Link, NavLink } from "react-router-dom";
import { FiVideo, FiGithub, FiBarChart2, FiUser, FiLogOut } from "react-icons/fi";
import useStore from "../hooks/useStore";
import AuthModal from "./AuthModal";

export default function Layout() {
  const { user, logout } = useStore();
  const [showAuth, setShowAuth] = useState(false);

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="border-b border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-6">
              <Link to="/" className="flex items-center gap-2">
                <FiVideo className="w-6 h-6 text-primary-600" />
                <span className="text-xl font-bold bg-gradient-to-r from-primary-600 to-primary-400 bg-clip-text text-transparent">
                  VidSynth
                </span>
              </Link>

              {user && (
                <NavLink
                  to="/analytics"
                  className={({ isActive }) =>
                    `flex items-center gap-1.5 text-sm font-medium transition-colors ${
                      isActive
                        ? "text-primary-600"
                        : "text-gray-500 hover:text-gray-700 dark:hover:text-gray-300"
                    }`
                  }
                >
                  <FiBarChart2 className="w-4 h-4" />
                  Analytics
                </NavLink>
              )}
            </div>

            <div className="flex items-center gap-3">
              {user ? (
                <div className="flex items-center gap-3">
                  <span className="text-sm text-gray-600 dark:text-gray-400 flex items-center gap-1">
                    <FiUser className="w-3.5 h-3.5" />
                    {user.username || user.email}
                  </span>
                  <button
                    onClick={logout}
                    className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-500"
                    title="Sign out"
                  >
                    <FiLogOut className="w-4 h-4" />
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setShowAuth(true)}
                  className="px-3 py-1.5 text-sm font-medium text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/20 rounded-lg transition-colors"
                >
                  Sign In
                </button>
              )}

              <a
                href="https://github.com/aniruddha-09/VidSynth"
                target="_blank"
                rel="noopener noreferrer"
                className="text-gray-500 hover:text-gray-700 dark:hover:text-gray-300 transition-colors"
              >
                <FiGithub className="w-5 h-5" />
              </a>
            </div>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <Outlet />
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 dark:border-gray-800 py-4">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-center text-sm text-gray-500">
            VidSynth &mdash; AI-powered video analysis
          </p>
        </div>
      </footer>

      {showAuth && <AuthModal onClose={() => setShowAuth(false)} />}
    </div>
  );
}
