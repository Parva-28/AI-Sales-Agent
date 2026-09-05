package com.futurrizon.aisalesagent.ui.navigation

import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.navigation.NavDestination.Companion.hierarchy
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.futurrizon.aisalesagent.ui.screens.*
import com.futurrizon.aisalesagent.ui.theme.*

import androidx.compose.foundation.border

data class BottomNavItem(
    val route: String,
    val label: String,
    val icon: ImageVector,
    val selectedIcon: ImageVector
)

val bottomNavItems = listOf(
    BottomNavItem("dashboard", "Home", Icons.Outlined.Home, Icons.Filled.Home),
    BottomNavItem("discovery", "Discover", Icons.Outlined.Explore, Icons.Filled.Explore),
    BottomNavItem("leads", "Leads", Icons.Outlined.People, Icons.Filled.People),
    BottomNavItem("analytics", "Analytics", Icons.Outlined.BarChart, Icons.Filled.BarChart)
)

private val mainRoutes = bottomNavItems.map { it.route }

@Composable
fun AppNavigation() {
    val navController = rememberNavController()
    val navBackStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = navBackStackEntry?.destination?.route

    val showBottomBar = currentRoute in mainRoutes

    Scaffold(
        containerColor = Canvas,
        bottomBar = {
            if (showBottomBar) {
                NavigationBar(
                    containerColor = Surface,
                    contentColor = TextPrimary,
                    tonalElevation = 0.dp,
                    modifier = Modifier.border(1.dp, BorderDefault)
                ) {
                    bottomNavItems.forEach { item ->
                        val selected = navBackStackEntry?.destination?.hierarchy?.any {
                            it.route == item.route
                        } == true

                        NavigationBarItem(
                            icon = {
                                Icon(
                                    imageVector = if (selected) item.selectedIcon else item.icon,
                                    contentDescription = item.label
                                )
                            },
                            label = {
                                Text(
                                    text = item.label,
                                    style = MaterialTheme.typography.labelSmall,
                                    fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal
                                )
                            },
                            selected = selected,
                            onClick = {
                                navController.navigate(item.route) {
                                    popUpTo(navController.graph.findStartDestination().id) {
                                        saveState = true
                                    }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = Brand,
                                selectedTextColor = Brand,
                                unselectedIconColor = TextMuted,
                                unselectedTextColor = TextMuted,
                                indicatorColor = BrandTint
                            )
                        )
                    }
                }
            }
        }
    ) { paddingValues ->
        NavHost(
            navController = navController,
            startDestination = "sign_in",
            modifier = Modifier.padding(paddingValues)
        ) {
            composable("sign_in") {
                SignInScreen(
                    onSignIn = {
                        navController.navigate("dashboard") {
                            popUpTo("sign_in") { inclusive = true }
                        }
                    }
                )
            }

            composable("dashboard") {
                DashboardScreen(navController = navController)
            }

            composable("discovery") {
                LeadDiscoveryScreen(navController = navController)
            }

            composable("leads") {
                LeadsListScreen(navController = navController)
            }

            composable("analytics") {
                AnalyticsScreen()
            }

            composable("lead_detail/{leadId}") { backStackEntry ->
                val leadId = backStackEntry.arguments?.getString("leadId") ?: ""
                LeadDetailScreen(leadId = leadId, navController = navController)
            }

            composable("voice_call/{leadId}") { backStackEntry ->
                val leadId = backStackEntry.arguments?.getString("leadId") ?: ""
                VoiceCallScreen(leadId = leadId, navController = navController)
            }

            composable("call_outcome") {
                CallOutcomeScreen(navController = navController)
            }
        }
    }
}
