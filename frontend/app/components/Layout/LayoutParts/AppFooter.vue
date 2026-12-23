<template>
  <v-footer
    color="primary"
    padless
    app
  >
    <v-row
      justify="center"
      align="center"
      density="comfortable"
      no-gutters
    >
      <v-col
        class="py-2 text-center white--text"
        cols="12"
      >
        <!-- KH: icon buttons have a name for screen readers (aria-label) -->
        <v-btn
          color="white"
          icon
          href="https://github.com/mealie-recipes/mealie"
          target="_blank"
          aria-label="GitHub"
        >
          <v-icon>
            {{ $globals.icons.github }}
          </v-icon>
        </v-btn>
        {{ new Date().getFullYear() }} — <strong> Mealie </strong>
      </v-col>
    </v-row>
  </v-footer>
</template>
