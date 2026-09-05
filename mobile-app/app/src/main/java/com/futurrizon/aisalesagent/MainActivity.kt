package com.futurrizon.aisalesagent

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.futurrizon.aisalesagent.ui.navigation.AppNavigation
import com.futurrizon.aisalesagent.ui.theme.AISalesAgentTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AISalesAgentTheme {
                AppNavigation()
            }
        }
    }
}
