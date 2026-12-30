/* Ask one question through the C ABI and stream the answer.
   Usage: examples/c/text_chat [model-file] [question] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "qwen3_4b.h"

static int fail(const char* what) {
  fprintf(stderr, "%s failed: %s\n", what, q3_last_error());
  return 1;
}

/* Prints the "delta" string of one update; the JSON escapes are decoded for the common cases. */
static int32_t on_update(const char* json, uint64_t size, void* user) {
  (void)size;
  (void)user;
  const char* p = strstr(json, "\"delta\":\"");
  if (!p) return 0;
  for (p += 9; *p && *p != '"'; ++p) {
    if (*p == '\\' && p[1]) {
      ++p;
      putchar(*p == 'n' ? '\n' : *p == 't' ? '\t' : *p);
    } else {
      putchar(*p);
    }
  }
  fflush(stdout);
  return 0;
}

static q3_json_options options(const char* text) {
  q3_json_options o = {sizeof(q3_json_options), Q3_ABI_VERSION, text, strlen(text)};
  return o;
}

int main(int argc, char** argv) {
  const char* model_file = argc > 1 ? argv[1] : "models/targets/pnpu/Qwen3-4B-Q4_K_M.pnpu";
  const char* question = argc > 2 ? argv[2] : "Name three primary colors.";
  char model_json[4096], request_json[8192];
  /* The arguments are written into JSON as they are; keep them free of quotes and backslashes. */
  snprintf(model_json, sizeof model_json, "{\"model_file\":\"%s\"}", model_file);
  snprintf(request_json, sizeof request_json,
           "{\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}],\"max_new_tokens\":256,"
           "\"do_sample\":true,\"temperature\":0.7,\"top_p\":0.8,\"top_k\":20}", question);

  q3_handle model = 0, request = 0;
  q3_json_options model_options = options(model_json);
  if (q3_model_open(NULL, &model_options, &model) != Q3_OK) return fail("q3_model_open");
  int rc = 0;
  q3_json_options request_options = options(request_json);
  if (q3_request_create(model, &request_options, &request) != Q3_OK) {
    rc = fail("q3_request_create");
  } else {
    printf("User: %s\nAssistant: ", question);
    if (q3_request_execute(request, on_update, NULL) != Q3_OK) {
      rc = fail("q3_request_execute");
    } else {
      char* result = NULL;
      if (q3_request_result(request, &result) != Q3_OK) {
        rc = fail("q3_request_result");
      } else {
        const char* reason = strstr(result, "\"finish_reason\":");
        printf("\n%.*s\n", reason ? (int)strcspn(reason, ",}") : 0, reason ? reason : "");
        q3_buffer_free(result);
      }
    }
    q3_request_release(request);
  }
  if (q3_model_close(model) != Q3_OK) rc = fail("q3_model_close");
  return rc;
}
