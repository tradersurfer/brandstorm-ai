package co.jecigroup.namesift.results

/** Plain-English labels for the 45 trademark (Nice) classes, the same as the website's. */
object NiceClasses {
    val LABELS: Map<String, String> = mapOf(
        "001" to "Chemicals", "002" to "Paints", "003" to "Cosmetics & cleaning", "004" to "Oils & fuels",
        "005" to "Medicine & supplements", "006" to "Metal goods", "007" to "Machines", "008" to "Hand tools",
        "009" to "Software & electronics", "010" to "Medical devices", "011" to "Lighting & appliances",
        "012" to "Vehicles", "013" to "Firearms & fireworks", "014" to "Jewelry & watches", "015" to "Music instruments",
        "016" to "Paper & print", "017" to "Rubber & plastics", "018" to "Bags & leather", "019" to "Building materials",
        "020" to "Furniture", "021" to "Kitchen & housewares", "022" to "Rope & canvas", "023" to "Yarn & thread",
        "024" to "Textiles", "025" to "Clothing", "026" to "Sewing notions", "027" to "Rugs & flooring",
        "028" to "Toys & sports gear", "029" to "Meat, dairy & prepared food", "030" to "Coffee, bakery & snacks",
        "031" to "Fresh produce & plants", "032" to "Beer & soft drinks", "033" to "Wine & spirits",
        "034" to "Tobacco & cannabis accessories", "035" to "Business & advertising",
        "036" to "Finance, insurance & real estate", "037" to "Construction & repair", "038" to "Telecom",
        "039" to "Travel & delivery", "040" to "Manufacturing services", "041" to "Education & entertainment",
        "042" to "Tech & software services", "043" to "Restaurants & lodging", "044" to "Health & beauty services",
        "045" to "Legal & personal services",
    )

    private fun norm(code: String): String = code.filter(Char::isDigit).padStart(3, '0')

    /** "Clothing (25)", plain words first, the class number after. */
    fun label(code: String): String {
        val c = norm(code)
        return LABELS[c]?.let { "$it (${c.toInt()})" } ?: "class ${c.toIntOrNull() ?: code}"
    }

    /** "Clothing (25), Toys & sports gear (28) and 2 more" */
    fun list(codes: List<String>, max: Int = 3): String {
        val uniq = codes.map(::norm).distinct().sorted()
        val shown = uniq.take(max).joinToString(", ") { label(it) }
        return if (uniq.size > max) "$shown and ${uniq.size - max} more" else shown
    }
}
