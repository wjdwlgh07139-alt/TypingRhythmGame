using System.Text.Json.Serialization;

namespace TypingGame.Client.Models;

public record Syllable(
    [property: JsonPropertyName("time")] double Time,
    [property: JsonPropertyName("char")] string Char
);

public record Sentence(
    [property: JsonPropertyName("id")] int Id,
    [property: JsonPropertyName("startTime")] double StartTime,
    [property: JsonPropertyName("endTime")] double EndTime,
    [property: JsonPropertyName("sentence")] string FullText,
    [property: JsonPropertyName("syllables")] List<Syllable> Syllables
);
