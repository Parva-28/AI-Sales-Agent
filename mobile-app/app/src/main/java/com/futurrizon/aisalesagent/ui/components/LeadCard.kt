package com.futurrizon.aisalesagent.ui.components

import androidx.compose.foundation.border
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.futurrizon.aisalesagent.data.Lead
import com.futurrizon.aisalesagent.ui.theme.*

@Composable
fun LeadCard(
    lead: Lead,
    onClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    Row(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(SurfaceCard)
            .border(
                1.dp,
                if (lead.isDuplicate) Warning.copy(alpha = 0.5f) else BorderDefault,
                RoundedCornerShape(16.dp)
            )
            .clickable(onClick = onClick)
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        // Score Ring
        MiniScoreRing(
            score = lead.opportunityFit.total,
            color = scoreColor(lead.opportunityFit.total)
        )

        // Lead Info
        Column(
            modifier = Modifier.weight(1f),
            verticalArrangement = Arrangement.spacedBy(4.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = lead.name,
                    style = MaterialTheme.typography.titleSmall,
                    color = TextPrimary,
                    fontWeight = FontWeight.SemiBold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f)
                )

                if (lead.isDuplicate) {
                    StatusChip(
                        text = "Duplicate Risk",
                        color = Warning,
                        small = true
                    )
                }
            }

            Text(
                text = "${lead.title} · ${lead.company.name}",
                style = MaterialTheme.typography.bodySmall,
                color = TextSecondary,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )

            Row(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                StatusChip(
                    text = lead.status.replace("_", " ").replaceFirstChar { it.uppercase() },
                    color = statusColor(lead.status),
                    small = true
                )

                Text(
                    text = "Readiness ${lead.outreachReadiness.score}%",
                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                    color = if (lead.outreachReadiness.score >= 75) Success else TextMuted
                )

                Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    if (lead.email != null) {
                        Icon(
                            imageVector = Icons.Rounded.Email,
                            contentDescription = "Email available",
                            modifier = Modifier.size(12.dp),
                            tint = Success
                        )
                    }
                    if (lead.phone != null) {
                        Icon(
                            imageVector = Icons.Rounded.Phone,
                            contentDescription = "Phone verified",
                            modifier = Modifier.size(12.dp),
                            tint = Success
                        )
                    }
                    if (lead.linkedinProfile != null) {
                        Icon(
                            imageVector = Icons.Rounded.Link,
                            contentDescription = "LinkedIn available",
                            modifier = Modifier.size(12.dp),
                            tint = Brand
                        )
                    }
                }
            }
        }

        // Chevron
        Icon(
            imageVector = Icons.Rounded.ChevronRight,
            contentDescription = "View detail",
            tint = TextMuted,
            modifier = Modifier.size(20.dp)
        )
    }
}

fun statusColor(status: String): Color = when (status) {
    "contact_ready" -> Success
    "reviewed" -> Brand
    "new" -> Evidence
    "in_campaign" -> Warning
    "qualified" -> Success
    "not_qualified" -> Danger
    "duplicate_review" -> Warning
    "follow_up_required" -> Warning
    else -> TextMuted
}
