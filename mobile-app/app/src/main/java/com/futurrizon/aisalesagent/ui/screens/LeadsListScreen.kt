package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.FilterList
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Sort
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.LeadCard
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*

private val domainOptions = listOf("All Domains", "Healthcare", "Cloud & Tech", "AI & ML", "FinTech", "SharePoint")
private val statusOptions = listOf("All", "Contact Ready", "Reviewed", "New", "In Campaign", "Not Qualified")
private val scoreOptions = listOf("All Scores", "High Intent (≥80)", "Moderate (60-79)", "Low (<60)")
private val sortOptions = listOf("Fit Score", "Buying Intent", "Urgency", "Company")

@Composable
fun LeadsListScreen(navController: NavController) {
    var selectedDomain by remember { mutableStateOf("All Domains") }
    var selectedStatus by remember { mutableStateOf("All") }
    var selectedScoreRange by remember { mutableStateOf("All Scores") }
    var selectedSort by remember { mutableStateOf("Fit Score") }
    var searchQuery by remember { mutableStateOf("") }

    val allLeads = SalesAgentRepository.leads

    val filteredLeads = allLeads.filter { lead ->
        val matchesDomain = when (selectedDomain) {
            "All Domains" -> true
            "Healthcare" -> lead.company.industry.contains("Health", ignoreCase = true) || lead.company.industry.contains("Life", ignoreCase = true) || lead.company.industry.contains("Device", ignoreCase = true) || lead.requirementText.contains("EHR", ignoreCase = true) || lead.requirementText.contains("HIPAA", ignoreCase = true)
            "Cloud & Tech" -> lead.company.industry.contains("Tech", ignoreCase = true) || lead.company.industry.contains("SaaS", ignoreCase = true) || lead.requirementText.contains("Kubernetes", ignoreCase = true) || lead.requirementText.contains("AWS", ignoreCase = true) || lead.requirementText.contains("VMware", ignoreCase = true)
            "AI & ML" -> lead.company.industry.contains("AI", ignoreCase = true) || lead.company.industry.contains("Machine Learning", ignoreCase = true) || lead.requirementText.contains("RAG", ignoreCase = true) || lead.requirementText.contains("LLM", ignoreCase = true)
            "FinTech" -> lead.company.industry.contains("Finan", ignoreCase = true) || lead.company.industry.contains("Bank", ignoreCase = true) || lead.requirementText.contains("ISO 20022", ignoreCase = true) || lead.requirementText.contains("Ledger", ignoreCase = true)
            "SharePoint" -> lead.requirementText.contains("SharePoint", ignoreCase = true) || lead.requirementText.contains("M365", ignoreCase = true) || lead.requirementText.contains("Power Automate", ignoreCase = true)
            else -> true
        }

        val matchesStatus = when (selectedStatus) {
            "All" -> true
            "Contact Ready" -> lead.status == "contact_ready"
            "Reviewed" -> lead.status == "reviewed"
            "New" -> lead.status == "new"
            "In Campaign" -> lead.status == "in_campaign"
            "Not Qualified" -> lead.status == "not_qualified"
            else -> true
        }

        val matchesScore = when (selectedScoreRange) {
            "All Scores" -> true
            "High Intent (≥80)" -> lead.opportunityFit.total >= 80
            "Moderate (60-79)" -> lead.opportunityFit.total in 60..79
            "Low (<60)" -> lead.opportunityFit.total < 60
            else -> true
        }

        val matchesSearch = searchQuery.isBlank() ||
                lead.name.contains(searchQuery, ignoreCase = true) ||
                lead.company.name.contains(searchQuery, ignoreCase = true) ||
                lead.company.industry.contains(searchQuery, ignoreCase = true) ||
                lead.company.techStack.any { it.contains(searchQuery, ignoreCase = true) }

        matchesDomain && matchesStatus && matchesScore && matchesSearch
    }.sortedWith { a, b ->
        when (selectedSort) {
            "Fit Score" -> b.opportunityFit.total.compareTo(a.opportunityFit.total)
            "Buying Intent" -> b.opportunityFit.buyingIntent.compareTo(a.opportunityFit.buyingIntent)
            "Urgency" -> b.opportunityFit.urgency.compareTo(a.opportunityFit.urgency)
            "Company" -> a.company.name.compareTo(b.company.name)
            else -> 0
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
    ) {
        // Header
        Column(
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Column {
                    Text(
                        text = "Lead Workspace",
                        style = MaterialTheme.typography.headlineMedium,
                        color = TextPrimary,
                        fontWeight = FontWeight.Bold
                    )
                    Text(
                        text = "Showing ${filteredLeads.size} of ${allLeads.size} leads · ${allLeads.count { it.opportunityFit.total >= 80 }} High Intent",
                        style = MaterialTheme.typography.bodySmall,
                        color = TextSecondary
                    )
                }
            }

            // Search bar
            OutlinedTextField(
                value = searchQuery,
                onValueChange = { searchQuery = it },
                modifier = Modifier.fillMaxWidth(),
                placeholder = {
                    Text("Search by prospect, company or tech stack…", style = MaterialTheme.typography.bodyMedium, color = TextMuted)
                },
                leadingIcon = {
                    Icon(Icons.Rounded.Search, null, tint = TextMuted, modifier = Modifier.size(20.dp))
                },
                singleLine = true,
                textStyle = MaterialTheme.typography.bodyMedium.copy(color = TextPrimary),
                shape = RoundedCornerShape(14.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    unfocusedBorderColor = BorderDefault,
                    focusedBorderColor = Brand,
                    unfocusedContainerColor = SurfaceCard,
                    focusedContainerColor = SurfaceCard,
                    cursorColor = Brand
                )
            )

            // Domain / Industry Filter Chips
            LazyRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(domainOptions) { domain ->
                    StatusChip(
                        text = domain,
                        color = when (domain) {
                            "Healthcare" -> Success
                            "Cloud & Tech" -> Brand
                            "AI & ML" -> Evidence
                            "FinTech" -> Warning
                            "SharePoint" -> BrandLight
                            else -> Brand
                        },
                        selected = selectedDomain == domain,
                        onClick = { selectedDomain = domain }
                    )
                }
            }

            // Status Filter Chips
            LazyRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(statusOptions) { status ->
                    StatusChip(
                        text = status,
                        color = if (status == "All") Brand else when (status) {
                            "Contact Ready" -> Success
                            "Reviewed" -> Brand
                            "New" -> Evidence
                            "In Campaign" -> Warning
                            "Not Qualified" -> Danger
                            else -> TextMuted
                        },
                        selected = selectedStatus == status,
                        onClick = { selectedStatus = status }
                    )
                }
            }

            // Score Range & Sort Controls
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                LazyRow(
                    modifier = Modifier.weight(1f),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    items(scoreOptions) { scoreBand ->
                        StatusChip(
                            text = scoreBand,
                            color = Evidence,
                            selected = selectedScoreRange == scoreBand,
                            small = true,
                            onClick = { selectedScoreRange = scoreBand }
                        )
                    }
                }
            }

            // Sort row
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    Icon(Icons.Rounded.Sort, null, Modifier.size(14.dp), tint = TextMuted)
                    Text("Sort:", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                }

                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    sortOptions.forEach { sortOption ->
                        StatusChip(
                            text = sortOption,
                            color = Brand,
                            selected = selectedSort == sortOption,
                            small = true,
                            onClick = { selectedSort = sortOption }
                        )
                    }
                }
            }
        }

        // Lead list
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
            contentPadding = PaddingValues(bottom = 90.dp)
        ) {
            items(filteredLeads, key = { it.id }) { lead ->
                LeadCard(
                    lead = lead,
                    onClick = { navController.navigate("lead_detail/${lead.id}") }
                )
            }

            if (filteredLeads.isEmpty()) {
                item {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 48.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Column(
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Icon(Icons.Rounded.FilterList, null, Modifier.size(36.dp), tint = TextMuted)
                            Text(
                                text = "No leads match this filter combination",
                                style = MaterialTheme.typography.bodyMedium,
                                color = TextMuted
                            )
                        }
                    }
                }
            }
        }
    }
}
