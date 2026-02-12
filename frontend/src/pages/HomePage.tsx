import { Link, Navigate } from 'react-router-dom'
import { Button, Card } from '@/components/common'
import { useAppSelector } from '@/store/hooks'
import Header from '@/components/layout/Header'

const HomePage = () => {
  const { isAuthenticated, user, loading } = useAppSelector((state) => state.auth)

  // Wait for auth check to complete
  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-textSecondary">Loading...</p>
        </div>
      </div>
    )
  }

  // If authenticated with a valid user, redirect to dashboard
  if (isAuthenticated && user) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header />
      
      {/* Hero Section */}
      <section className="bg-secondary text-white py-16 px-4">
        <div className="max-w-6xl mx-auto">
          <div className="text-center">
            <h1 className="text-3xl md:text-4xl font-bold mb-4">
              AASTU Fitness
              <span className="text-primary block mt-1">Challenge Platform</span>
            </h1>
            <p className="text-base md:text-lg text-gray-300 mb-6 max-w-2xl mx-auto">
              Engage students and staff, track progress, and build a healthier campus through 
              competitive fitness challenges and team activities.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Link to="/login">
                <Button variant="primary" size="md" className="min-w-[160px]">
                  Get Started
                </Button>
              </Link>
              <Link to="/register">
                <Button variant="outline" size="md" className="min-w-[160px] bg-transparent border-white text-white hover:bg-white hover:text-secondary">
                  Create Account
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-16 px-4 flex-1">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-2xl font-bold text-center mb-10 text-textPrimary">
            Why Choose AASTU Fitness?
          </h2>
          <div className="grid md:grid-cols-3 gap-6">
            <Card className="text-center p-6">
              <div className="text-4xl mb-3">🏋️</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">Track Workouts</h3>
              <p className="text-sm text-textSecondary">
                Submit your workouts easily. HR reviews and approves submissions to ensure 
                accuracy and fairness in competitions.
              </p>
            </Card>

            <Card className="text-center p-6">
              <div className="text-4xl mb-3">🎯</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">Join Challenges</h3>
              <p className="text-sm text-textSecondary">
                Participate in fitness events and challenges. Compete individually 
                or as part of a team to achieve your goals.
              </p>
            </Card>

            <Card className="text-center p-6">
              <div className="text-4xl mb-3">🏆</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">Leaderboards</h3>
              <p className="text-sm text-textSecondary">
                See where you rank on campus-wide leaderboards. Track your progress and 
                compete with others in real-time.
              </p>
            </Card>

            <Card className="text-center p-6">
              <div className="text-4xl mb-3">⭐</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">Achievements</h3>
              <p className="text-sm text-textSecondary">
                Unlock achievements as you reach milestones. Earn points and recognition 
                for your fitness journey.
              </p>
            </Card>

            <Card className="text-center p-6">
              <div className="text-4xl mb-3">👥</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">Team Building</h3>
              <p className="text-sm text-textSecondary">
                Form teams and compete together. Build camaraderie and motivation through 
                collaborative fitness goals.
              </p>
            </Card>

            <Card className="text-center p-6">
              <div className="text-4xl mb-3">📊</div>
              <h3 className="text-lg font-semibold mb-2 text-textPrimary">HR Management</h3>
              <p className="text-sm text-textSecondary">
                HR admins can create events, approve workouts, and manage teams. 
                Comprehensive tools for wellness programs.
              </p>
            </Card>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section className="py-16 px-4 bg-surfaceAlt">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-2xl font-bold text-center mb-10 text-textPrimary">
            How It Works
          </h2>
          <div className="grid md:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="w-12 h-12 bg-primary rounded-full flex items-center justify-center text-secondary text-xl font-bold mx-auto mb-3">
                1
              </div>
              <h3 className="text-base font-semibold mb-1 text-textPrimary">Sign Up</h3>
              <p className="text-sm text-textSecondary">
                Create your account as an employee or HR admin
              </p>
            </div>

            <div className="text-center">
              <div className="w-12 h-12 bg-primary rounded-full flex items-center justify-center text-secondary text-xl font-bold mx-auto mb-3">
                2
              </div>
              <h3 className="text-base font-semibold mb-1 text-textPrimary">Join Events</h3>
              <p className="text-sm text-textSecondary">
                Browse and join fitness challenges created by HR
              </p>
            </div>

            <div className="text-center">
              <div className="w-12 h-12 bg-primary rounded-full flex items-center justify-center text-secondary text-xl font-bold mx-auto mb-3">
                3
              </div>
              <h3 className="text-base font-semibold mb-1 text-textPrimary">Submit Workouts</h3>
              <p className="text-sm text-textSecondary">
                Record your workouts and submit for HR approval
              </p>
            </div>

            <div className="text-center">
              <div className="w-12 h-12 bg-primary rounded-full flex items-center justify-center text-secondary text-xl font-bold mx-auto mb-3">
                4
              </div>
              <h3 className="text-base font-semibold mb-1 text-textPrimary">Compete & Win</h3>
              <p className="text-sm text-textSecondary">
                Track progress on leaderboards and unlock achievements
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-16 px-4">
        <div className="max-w-3xl mx-auto text-center">
          <Card className="p-10 bg-surface border border-border">
            <h2 className="text-2xl font-bold mb-3 text-textPrimary">
              Ready to Get Started?
            </h2>
            <p className="text-base text-textSecondary mb-6">
              Join AASTU's fitness challenge today and start your wellness journey.
            </p>
            <div className="flex flex-col sm:flex-row gap-3 justify-center">
              <Link to="/login">
                <Button variant="primary" size="md" className="min-w-[160px]">
                  Sign In
                </Button>
              </Link>
              <Link to="/register">
                <Button variant="outline" size="md" className="min-w-[160px]">
                  Register Now
                </Button>
              </Link>
            </div>
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-secondary text-white py-10 px-4 mt-auto">
        <div className="max-w-6xl mx-auto">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            {/* Brand */}
            <div className="md:col-span-1">
              <div className="flex items-center space-x-2 mb-3">
                <video 
                  src="/aastu-logo.mp4" 
                  autoPlay 
                  loop 
                  muted 
                  playsInline
                  className="w-8 h-8 rounded object-cover"
                />
                <span className="text-lg font-bold">AASTU Fitness</span>
              </div>
              <p className="text-sm text-gray-400">
                Building a healthier campus community through fitness and teamwork.
              </p>
            </div>

            {/* Quick Links */}
            <div>
              <h4 className="font-semibold mb-3 text-primary">Quick Links</h4>
              <ul className="space-y-2 text-sm text-gray-400">
                <li><Link to="/login" className="hover:text-white transition-colors">Login</Link></li>
                <li><Link to="/register" className="hover:text-white transition-colors">Register</Link></li>
                <li><Link to="/dashboard" className="hover:text-white transition-colors">Dashboard</Link></li>
              </ul>
            </div>

            {/* Features */}
            <div>
              <h4 className="font-semibold mb-3 text-primary">Features</h4>
              <ul className="space-y-2 text-sm text-gray-400">
                <li>Workout Tracking</li>
                <li>Fitness Challenges</li>
                <li>Leaderboards</li>
                <li>Team Competitions</li>
              </ul>
            </div>

            {/* Contact */}
            <div>
              <h4 className="font-semibold mb-3 text-primary">Contact</h4>
              <ul className="space-y-2 text-sm text-gray-400">
                <li>AASTU Campus</li>
                <li>Addis Ababa, Ethiopia</li>
                <li>fitness@aastu.edu.et</li>
              </ul>
            </div>
          </div>

          {/* Bottom Bar */}
          <div className="border-t border-gray-700 pt-6 flex flex-col md:flex-row justify-between items-center">
            <p className="text-sm text-gray-400">
              © {new Date().getFullYear()} AASTU Fitness. All rights reserved.
            </p>
            <div className="flex space-x-4 mt-3 md:mt-0">
              <span className="text-sm text-gray-400">Privacy Policy</span>
              <span className="text-sm text-gray-400">Terms of Service</span>
            </div>
          </div>
        </div>
      </footer>
    </div>
  )
}

export default HomePage
