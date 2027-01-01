const catalog=[
  {
    "id": "miller",
    "act": 1,
    "title": "Reaching Clearfell",
    "area": "The Riverbank",
    "targets": {
      "*": [
        "The Bloated Miller",
        "Clearfell Encampment"
      ]
    },
    "bg": "Следвай брега, победи Miller и влез в лагера. Говори с Renly и Una.",
    "en": "Follow the bank, defeat Miller, enter camp and talk to Renly and Una.",
    "boss": {
      "name": "The Bloated Miller",
      "bg": "Отстъпи встрани при засилването му.",
      "en": "Sidestep his charge."
    },
    "kind": "quest"
  },
  {
    "id": "beira",
    "act": 1,
    "title": "Beira of the Rotten Pack",
    "area": "Clearfell",
    "targets": {
      "*": [
        "Beira of the Rotten Pack",
        "Beira"
      ]
    },
    "bg": "Победи Beira и използвай главата за +10% Cold Resistance.",
    "en": "Defeat Beira and use her head for +10% cold resistance.",
    "boss": {
      "name": "Beira",
      "bg": "Излез от ледените полета.",
      "en": "Move out of the ice patches."
    },
    "kind": "bonus"
  },
  {
    "id": "mud",
    "act": 1,
    "title": "Treacherous Ground",
    "area": "Mud Burrow",
    "targets": {
      "*": [
        "Mud Burrow",
        "The Devourer"
      ],
      "Clearfell Encampment": [
        "Renly"
      ]
    },
    "bg": "Влез от Clearfell, убий Devourer и се върни при Renly.",
    "en": "Enter from Clearfell, kill the Devourer and return to Renly.",
    "boss": {
      "name": "The Devourer",
      "bg": "Смени мястото си, когато се зарови.",
      "en": "Reposition when it burrows."
    },
    "kind": "quest"
  },
  {
    "id": "secrets",
    "act": 1,
    "title": "Secrets in the Dark",
    "area": "The Grelwood / The Red Vale",
    "targets": {
      "*": [
        "Tree of Souls",
        "The Red Vale",
        "Obelisk of Rust",
        "The Rust King"
      ]
    },
    "bg": "Намери дървото. Активирай 3 обелиска в Red Vale. След боса занеси частите на Renly и се върни при дървото.",
    "en": "Find the tree. Activate 3 obelisks in Red Vale. After the boss, take the parts to Renly and return to the tree.",
    "boss": {
      "name": "The Rust King",
      "bg": "Постави Lightning Rod при боса и се движи между залповете.",
      "en": "Place rods by the boss and move between volleys."
    },
    "kind": "quest"
  },
  {
    "id": "shade",
    "act": 1,
    "title": "The Mysterious Shade",
    "area": "The Grim Tangle",
    "targets": {
      "*": [
        "The Grim Tangle",
        "Summon Una",
        "Cemetery of the Eternals",
        "Una"
      ],
      "Clearfell Encampment": [
        "Una"
      ]
    },
    "bg": "Повикай Una при корените. Мини през гробището и ѝ занеси пръстена на Lachlann.",
    "en": "Summon Una at the roots. Cross the cemetery and bring Lachlann’s ring to her.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "stones",
    "act": 1,
    "title": "Sorrow Among Stones",
    "area": "Cemetery of the Eternals",
    "targets": {
      "*": [
        "Lachlann",
        "Mausoleum of the Praetor",
        "Tomb of the Consort",
        "Memorial Gate"
      ]
    },
    "bg": "Вземи частите от Draven и Asinia в двете гробници. Отвори портата и победи Lachlann.",
    "en": "Collect both halves from Draven and Asinia in the tombs. Open the gate and defeat Lachlann.",
    "boss": {
      "name": "Lachlann",
      "bg": "Пази дистанция и остави свободен път за отстъпление.",
      "en": "Keep your distance and leave a path to retreat."
    },
    "kind": "quest"
  },
  {
    "id": "hunt",
    "act": 1,
    "title": "The Hunt Begins",
    "area": "Hunting Grounds",
    "targets": {
      "*": [
        "Delwyn",
        "Azmeri Spirit"
      ]
    },
    "bg": "Говори с Delwyn. Следвай духа, победи обладаното чудовище и се върни при него.",
    "en": "Talk to Delwyn. Follow the spirit, defeat its host and speak to him again.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "crow",
    "act": 1,
    "title": "The Crowbell",
    "area": "Hunting Grounds",
    "targets": {
      "*": [
        "The Crowbell",
        "Crowbell"
      ]
    },
    "bg": "Потърси страничната арена. След победата използвай книгата за 2 точки.",
    "en": "Look for the side arena. Use the book after the fight for 2 points.",
    "boss": {
      "name": "The Crowbell",
      "bg": "Следвай го между арените и избягвай удара с камбаната.",
      "en": "Follow it between arenas and dodge the bell slam."
    },
    "kind": "bonus"
  },
  {
    "id": "altars",
    "act": 1,
    "title": "Ominous Altars",
    "area": "Hunting Grounds → Freythorn",
    "targets": {
      "*": [
        "Freythorn",
        "Ritual Altar",
        "The Cultists' Conquest",
        "Gembloom Skull",
        "Finn"
      ],
      "Hunting Grounds": [
        "Freythorn",
        "Ritual Altar"
      ],
      "Freythorn": [
        "Ritual Altar",
        "The Cultists' Conquest",
        "Gembloom Skull",
        "The King in the Mists"
      ],
      "Clearfell Encampment": [
        "Waypoint"
      ]
    },
    "bg": "Влез във Freythorn от Hunting Grounds. Изчисти 3 олтара, после последния. Използвай Gembloom Skull за +30 Spirit и говори с Finn.",
    "en": "Enter Freythorn from Hunting Grounds. Clear 3 altars, then the last one. Use the Gembloom Skull for +30 Spirit and speak to Finn.",
    "boss": {
      "name": "The King in the Mists",
      "bg": "Излизай от червените локви. При възстановяване на живота му изчакай втората фаза. E → Q × 3 → Lightning Arrow.",
      "en": "Avoid red pools. When he heals, prepare for phase two. E → Q × 3 → Lightning Arrow."
    },
    "kind": "quest"
  },
  {
    "id": "lute",
    "act": 1,
    "title": "The Lost Lute",
    "area": "Ogham Farmlands",
    "targets": {
      "*": [
        "Ogham Farmlands",
        "Una's Hut",
        "Una's Lute",
        "Lute Box"
      ],
      "Ogham Farmlands": [
        "Una's Hut",
        "Lute Box",
        "Una's Lute"
      ],
      "Clearfell Encampment": [
        "Una",
        "Waypoint"
      ]
    },
    "guidance": {
      "Clearfell Encampment": {
        "bg": "Имаш лютнята? Върни я на Una. Ако още я търсиш, тръгни към Ogham Farmlands. От „Цел за F6“ избери Una или Waypoint.",
        "en": "Have the lute? Return it to Una. Otherwise head to Ogham Farmlands. Choose Una or Waypoint under F6 target."
      },
      "Ogham Farmlands": {
        "bg": "Потърси Una's Hut и отвори Lute Box. Вземи Una's Lute и я върни на Una в Clearfell Encampment.",
        "en": "Look for Una's Hut and open the Lute Box. Take Una's Lute back to Una in Clearfell Encampment."
      }
    },
    "bg": "Намери къщата на Una, вземи лютнята и ѝ я върни за книгата с 2 точки.",
    "en": "Find Una’s hut, collect the lute and return it to her for the two-point book.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "forge",
    "act": 1,
    "title": "Finding the Forge",
    "area": "Ogham Village",
    "targets": {
      "*": [
        "Ogham Village",
        "Renly's Workshop",
        "Smithing Tools",
        "Renly's Smithing Tools"
      ],
      "Clearfell Encampment": [
        "Renly"
      ]
    },
    "bg": "Вземи инструментите от работилницата и ги занеси на Renly за Salvage Bench.",
    "en": "Retrieve the tools from the workshop and return them to Renly for the Salvage Bench.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "trail",
    "act": 1,
    "title": "The Trail of Corruption",
    "area": "Hunting Grounds → Ogham Village",
    "targets": {
      "*": [
        "Ogham Farmlands",
        "Ogham Village",
        "The Executioner",
        "Leitis"
      ]
    },
    "bg": "Прекоси фермите, победи Executioner в селото, освободи Leitis и говори с нея.",
    "en": "Cross the farms, defeat the Executioner in the village, free Leitis and speak to her.",
    "boss": {
      "name": "The Executioner",
      "bg": "Излез от зоната на удара с брадвата.",
      "en": "Move away from the axe slam."
    },
    "kind": "quest"
  },
  {
    "id": "candle",
    "act": 1,
    "title": "Candlemass, the Living Rite",
    "area": "Ogham Manor",
    "targets": {
      "*": [
        "Candlemass",
        "Candlemass the Living Rite"
      ]
    },
    "bg": "Потърси страничната зала и използвай предмета от Candlemass за бонус към живота.",
    "en": "Find the side chamber and use the drop from Candlemass for a life bonus.",
    "boss": {
      "name": "Candlemass",
      "bg": "Пази дистанция от огъня.",
      "en": "Keep away from fire."
    },
    "kind": "bonus"
  },
  {
    "id": "wolf",
    "act": 1,
    "title": "The Mad Wolf of Ogham",
    "area": "The Manor Ramparts → Ogham Manor",
    "targets": {
      "*": [
        "The Manor Ramparts",
        "Ogham Manor",
        "Count Geonor",
        "The Mad Wolf"
      ],
      "Clearfell Encampment": [
        "The Hooded One"
      ]
    },
    "bg": "Влез в имението, слез до Geonor и го победи. Говори с Hooded One в лагера.",
    "en": "Enter the manor, descend to Geonor and defeat him. Speak to the Hooded One in camp.",
    "boss": {
      "name": "Count Geonor",
      "bg": "При мъгла се движи и избягвай атаките от края на арената. Провери Cold Resistance.",
      "en": "Keep moving in the mist and dodge attacks from the edge. Check cold resistance."
    },
    "kind": "quest"
  },
  {
    "id": "arms",
    "act": 1,
    "title": "A Call to Arms",
    "area": "Clearfell Encampment",
    "targets": {
      "*": [
        "Varric",
        "Threatened Village",
        "Court Guards"
      ]
    },
    "bg": "Ако е активно, събери припаси и говори с Varric за пътуване до Threatened Village.",
    "en": "If active, collect supplies and talk to Varric to travel to the Threatened Village.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "blood",
    "act": 1,
    "title": "Forged in Blood",
    "area": "Mausoleum of the Praetor",
    "targets": {
      "*": [
        "Summon Varric",
        "Blood Basin",
        "Reforging Hammer",
        "Varric"
      ]
    },
    "bg": "Повикай Varric, потърси механизма до запечатаната зала и върни Reforging Hammer.",
    "en": "Summon Varric, look for the switch by the sealed room and bring back the Reforging Hammer.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "dead",
    "act": 1,
    "title": "The Restless Dead",
    "area": "Crimson Cemetery",
    "targets": {
      "*": [
        "Varric",
        "Crimson Cemetery"
      ]
    },
    "bg": "Събери припаси. Пътувай с Varric до Crimson Cemetery и спечели битката.",
    "en": "Gather supplies, travel with Varric to the Crimson Cemetery and win the battle.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "runes",
    "act": 1,
    "title": "Blank Runes",
    "area": "Clearfell Encampment",
    "targets": {
      "*": [
        "Renly",
        "Blank Rune"
      ]
    },
    "bg": "Провери задачата за руни при Renly в лагера. Следвай активния вариант в дневника.",
    "en": "Check Renly’s rune task in camp. Follow the active variant in your journal.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "cracks",
    "act": 1,
    "title": "Cracks in the Earth",
    "area": "Clearfell",
    "targets": {
      "*": [
        "Mortimer",
        "Abyssal Fissure",
        "Abyss"
      ]
    },
    "bg": "Ако се появи пукнатина, проследи я, затвори я и говори с Mortimer.",
    "en": "If a fissure appears, follow it, close it and speak to Mortimer.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "beacons",
    "act": 1,
    "title": "Ancient Beacons",
    "area": "Act 1",
    "targets": {
      "*": [
        "Ancient Beacon"
      ]
    },
    "bg": "При среща с маяк победи чудовищата близо до него.",
    "en": "If a beacon appears, defeat monsters near it.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "seeker",
    "act": 1,
    "title": "The Runeseeker",
    "area": "Act 1",
    "targets": {
      "*": [
        "Farrow",
        "Verisium Anvil",
        "Runestones"
      ]
    },
    "bg": "Ако задачата е активна, следвай указанията на Farrow за камъните и наковалнята.",
    "en": "If active, follow Farrow’s instructions for the stones and anvil.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "grim",
    "act": 1,
    "title": "Grim Portents",
    "area": "Act 1",
    "targets": {
      "*": [
        "Ritual Altar"
      ]
    },
    "bg": "При активна задача изчисти ритуалите в ранните зони, посочени в дневника.",
    "en": "If active, clear rituals in the early areas listed by your journal.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "grave",
    "act": 1,
    "title": "Grave Tidings",
    "area": "Act 1",
    "targets": {
      "*": [
        "Ritual Altar"
      ]
    },
    "bg": "При активна задача изпълни ритуалите в зоните от списъка в дневника.",
    "en": "If active, complete rituals in the areas on your journal list.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "prospero",
    "act": 1,
    "title": "Prospero's Offer",
    "area": "Cemetery of the Eternals",
    "targets": {
      "*": [
        "Prospero"
      ]
    },
    "bg": "Само за Shadow. При достъп до гроба слез и говори с Prospero.",
    "en": "Shadow only. Descend into the grave if available and talk to Prospero.",
    "boss": null,
    "kind": "shadow"
  }
]
.concat([
  {
    "id": "a2_pass",
    "act": 2,
    "title": "Earning Passage",
    "area": "Vastiri Outskirts",
    "targets": {
      "*": []
    },
    "bg": "Намери и унищожи Hyenic Raiders във Vastiri Outskirts. Следвай текущата стъпка в журнала. После потърси Rathbreaker.",
    "en": "Find and defeat the Hyenic Raiders in Vastiri Outskirts. Follow the tracker, then look for Rathbreaker.",
    "boss": null,
    "kind": "quest",
    "manual_targets": {
      "Rathbreaker": {
        "bg": "Победи Rathbreaker. F6 търси само името му върху картата.",
        "en": "Defeat Rathbreaker. F6 looks for his name on the map."
      },
      "The Ardura Caravan": {
        "bg": "Върни се при кервана и говори със Sekhema Asala.",
        "en": "Return to the caravan and speak with Sekhema Asala."
      },
      "Checkpoint": {
        "bg": "Само за ориентация. Checkpoint е контролна точка и не показва къде са Hyenic Raiders.",
        "en": "Landmark only. Checkpoint does not locate the Hyenic Raiders."
      }
    }
  },
  {
    "id": "a2_trail",
    "act": 2,
    "title": "The Trail of Corruption",
    "area": "The Ardura Caravan",
    "targets": {
      "*": [
        "Desert Map",
        "Mawdun Quarry"
      ],
      "Mawdun Quarry": [
        "Mawdun Mine"
      ],
      "Mawdun Mine": [
        "Rudja"
      ],
      "Traitor's Passage": [
        "The Halani Gates"
      ],
      "The Halani Gates": [
        "Jamanra"
      ],
      "Deshar": [
        "Path of Mourning"
      ],
      "Path of Mourning": [
        "The Spires of Deshar"
      ],
      "The Spires of Deshar": [
        "Tor Gul"
      ],
      "The Dreadnought": [
        "Dreadnought Vanguard"
      ],
      "Dreadnought Vanguard": [
        "Jamanra"
      ],
      "Dreadnought": [
        "Dreadnought Vanguard"
      ]
    },
    "bg": "Избери Mawdun Quarry на Desert Map. През Mawdun Mine стигни до Rudja. После потърси Traitor's Passage.",
    "en": "Choose Mawdun Quarry on the Desert Map. Find Rudja in Mawdun Mine, then seek Traitor's Passage.",
    "boss": null,
    "kind": "quest",
    "guidance": {
      "Mawdun Quarry": {
        "bg": "Намери входа към мината.",
        "en": "Find the mine entrance."
      },
      "Mawdun Mine": {
        "bg": "Победи Rudja и се върни в кервана.",
        "en": "Defeat Rudja and return to the caravan."
      },
      "Traitor's Passage": {
        "bg": "Продължи към портите.",
        "en": "Continue to the gates."
      },
      "The Halani Gates": {
        "bg": "След срещата с Jamanra провери трите задачи за Horn of the Vastiri.",
        "en": "After facing Jamanra, check the three quests for the Horn of the Vastiri."
      },
      "Deshar": {
        "bg": "Следвай пътя към кулите.",
        "en": "Follow the path towards the spires."
      },
      "Path of Mourning": {
        "bg": "Влез в кулите.",
        "en": "Enter the spires."
      },
      "The Spires of Deshar": {
        "bg": "Победи Tor Gul и се върни в кервана.",
        "en": "Defeat Tor Gul and return to the caravan."
      },
      "The Dreadnought": {
        "bg": "Продължи към авангарда.",
        "en": "Advance to the vanguard."
      },
      "Dreadnought Vanguard": {
        "bg": "Победи Jamanra the Abomination.",
        "en": "Defeat Jamanra the Abomination."
      },
      "Dreadnought": {
        "bg": "Продължи към авангарда.",
        "en": "Advance to the vanguard."
      }
    }
  },
  {
    "id": "a2_water",
    "act": 2,
    "title": "The City of Seven Waters",
    "area": "Keth",
    "targets": {
      "*": [
        "The Lost City",
        "Buried Shrines",
        "Azarian"
      ]
    },
    "bg": "През The Lost City влез в Buried Shrines. Победи Azarian и занеси Essence of Water на Zarka.",
    "en": "Cross The Lost City to Buried Shrines. Defeat Azarian and bring the Essence of Water to Zarka.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "a2_ivory",
    "act": 2,
    "title": "A Theft of Ivory",
    "area": "Mastodon Badlands",
    "targets": {
      "*": [
        "The Bone Pits",
        "Iktab",
        "Ekbab"
      ]
    },
    "bg": "В The Bone Pits победи Iktab и Ekbab и вземи бивните.",
    "en": "Defeat Iktab and Ekbab in The Bone Pits and collect the tusks.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "a2_stone",
    "act": 2,
    "title": "A Crown of Stone",
    "area": "Valley of the Titans",
    "targets": {
      "*": [
        "The Titan Grotto",
        "Zalmarath"
      ]
    },
    "bg": "Активирай трите печата. В The Titan Grotto победи Zalmarath и вземи Flame Ruby.",
    "en": "Activate three seals. Defeat Zalmarath in The Titan Grotto and collect the Flame Ruby.",
    "boss": null,
    "kind": "quest"
  },
  {
    "id": "a2_power",
    "act": 2,
    "title": "Ascent to Power",
    "area": "Traitor's Passage",
    "targets": {
      "*": [
        "Balbala",
        "Trial of the Sekhemas"
      ]
    },
    "bg": "Победи Balbala и използвай Barya за Trial of the Sekhemas.",
    "en": "Defeat Balbala and use the Barya for the Trial of the Sekhemas.",
    "boss": null,
    "kind": "bonus"
  },
  {
    "id": "a2_vows",
    "act": 2,
    "title": "Ancient Vows",
    "area": "Valley of the Titans",
    "targets": {
      "*": [
        "Waypoint"
      ]
    },
    "bg": "Събери реликвите на Kabala от Keth и Sun от The Bone Pits. Постави ги на олтара в долината.",
    "en": "Collect the Kabala relic in Keth and the Sun relic in The Bone Pits. Place both at the valley altar.",
    "boss": null,
    "kind": "bonus"
  },
  {
    "id": "a2_letter",
    "act": 2,
    "title": "Tradition's Toll",
    "area": "Deshar",
    "targets": {
      "*": [
        "Shambrin"
      ]
    },
    "bg": "Намери Final Letter в Deshar и го занеси на Shambrin.",
    "en": "Find the Final Letter in Deshar and take it to Shambrin.",
    "boss": null,
    "kind": "bonus"
  },
  {
    "id": "a2_well",
    "act": 2,
    "title": "The Well of Souls",
    "area": "Mastodon Badlands",
    "targets": {
      "*": [
        "Lightless Passage",
        "The Well of Souls"
      ]
    },
    "bg": "Потърси Lightless Passage и продължи към The Well of Souls.",
    "en": "Find Lightless Passage and continue to The Well of Souls.",
    "boss": null,
    "kind": "bonus"
  },
  {
    "id": "a2_the_forgotten_prisoner",
    "act": 2,
    "title": "The Forgotten Prisoner",
    "area": "Act 2",
    "targets": {
      "*": []
    },
    "bg": "Само ако задачата е в журнала. Провери текущата цел там. Няма потвърден маршрут.",
    "en": "Only if listed in your journal. Check the current objective there. No verified route.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_back_in_the_bottle",
    "act": 2,
    "title": "Back in the Bottle",
    "area": "Act 2",
    "targets": {
      "*": []
    },
    "bg": "Само ако задачата е в журнала. Провери текущата цел там. Няма потвърден маршрут.",
    "en": "Only if listed in your journal. Check the current objective there. No verified route.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_the_trial_of_time",
    "act": 2,
    "title": "The Trial of Time",
    "area": "Act 2",
    "targets": {
      "*": [
        "Confluence"
      ]
    },
    "bg": "Влез в Confluence, за да започнеш изпитанието.",
    "en": "Start the trial by entering the Confluence.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_ancient_beacons",
    "act": 2,
    "title": "Ancient Beacons",
    "area": "Act 2",
    "targets": {
      "*": [
        "Ancient Beacon"
      ]
    },
    "bg": "Победи чудовищата около древния маяк, за да ги принесеш в жертва.",
    "en": "Kill the monsters surrounding the beacon to offer them as sacrifices.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_the_runeseeker",
    "act": 2,
    "title": "The Runeseeker",
    "area": "Act 2",
    "targets": {
      "*": [
        "Runestone"
      ]
    },
    "bg": "Претърси района за още рунически камъни.",
    "en": "Look for additional Runestones in this region.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_desert_omens",
    "act": 2,
    "title": "Desert Omens",
    "area": "Act 2",
    "targets": {
      "*": [
        "Ritual Altar"
      ]
    },
    "bg": "Виж зоните за Desert Omens в журнала. Завърши ритуалите там.",
    "en": "Check the areas listed under Desert Omens and finish the Rituals there.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_ash_and_bone",
    "act": 2,
    "title": "Ash and Bone",
    "area": "Act 2",
    "targets": {
      "*": [
        "Ritual Altar"
      ]
    },
    "bg": "Провери списъка за Ash and Bone. Завърши ритуалите в посочените зони.",
    "en": "Finish Rituals in the areas named specifically under Ash and Bone.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_a_call_to_arms",
    "act": 2,
    "title": "A Call to Arms",
    "area": "The Ardura Caravan",
    "targets": {
      "*": [
        "Varric"
      ]
    },
    "bg": "Върни се в The Ardura Caravan и говори с Varric за A Call to Arms.",
    "en": "Return to The Ardura Caravan and ask Varric about A Call to Arms.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_taming_the_serpents",
    "act": 2,
    "title": "Taming the Serpents",
    "area": "The Ardura Caravan",
    "targets": {
      "*": [
        "Varric"
      ]
    },
    "bg": "В The Ardura Caravan говори с Varric за Taming the Serpents.",
    "en": "Talk to Varric about Taming the Serpents at The Ardura Caravan.",
    "boss": null,
    "kind": "event"
  },
  {
    "id": "a2_what_lies_sealed",
    "act": 2,
    "title": "What Lies Sealed",
    "area": "Act 2",
    "targets": {
      "*": []
    },
    "bg": "Призови Varric според указанията в журнала.",
    "en": "Follow the journal prompt to summon Varric.",
    "boss": null,
    "kind": "event"
  }
]
);const ranger={"name": "Ranger · Lightning Arrow → Deadeye", "bg": "Групи · Lightning Arrow\nБос · E Frost Bomb → Q Lightning Rod × 3 → Lightning Arrow\nОтстъпление · Escape Shot", "en": "Packs · Lightning Arrow\nBoss · E Frost Bomb → Q Lightning Rod × 3 → Lightning Arrow\nRetreat · Escape Shot", "supports": {"Lightning Arrow": ["Innervate", "Elemental Armament I"], "Lightning Rod": ["Concentrated Area", "Elemental Armament I"], "Electrocuting Arrow": ["Innervate", "Lightning Attunement"]}, "precision": {"name": "Precision Salvo", "bg": "Точност и скорост", "en": "Accuracy and speed", "anchor": 63888, "steps": [[9275, "2% increased Attack Speed, 5% increased Accuracy Rating"], [5704, "2% increased Attack Speed, 5% increased Accuracy Rating"], [62166, "2% increased Attack Speed, 5% increased Accuracy Rating"], [19337, "8% increased Projectile Speed, 6% increased Attack Speed, 12% increased Accuracy Rating"]]}, "routes": [{"name": "Primal Sundering", "bg": "Елементални щети", "en": "Elemental damage", "anchor": 63888, "steps": [[26068, "10% increased Attack Damage"], [37389, "10% increased Attack Damage"], [28061, "12% increased Elemental Damage with Attacks"], [35878, "12% increased Elemental Damage with Attacks"], [50884, "12% Elemental Resistance Penetration, 8% increased Area of Effect for Attacks"]]}, {"name": "Escape Velocity", "bg": "Избягване и движение", "en": "Evasion and movement", "anchor": 35901, "steps": [[62464, "15% increased Evasion Rating"], [17854, "3% increased Movement Speed, 30% increased Evasion Rating"]]}]};const reference=ranger.supports;