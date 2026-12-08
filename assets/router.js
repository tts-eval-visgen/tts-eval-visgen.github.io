window.ROUTER = {
 "epsilon": 0.1625,
 "fixed": "b16_hybrid_p2d7",
 "actions": [
  {
   "id": "b4_hybrid_p2d1",
   "budget": 4,
   "streams": 2,
   "per_stream": 2,
   "cost": 10210.9
  },
  {
   "id": "b4_iterative",
   "budget": 4,
   "streams": 1,
   "per_stream": 4,
   "cost": 12207.2
  },
  {
   "id": "b8_hybrid_p4d1",
   "budget": 8,
   "streams": 4,
   "per_stream": 2,
   "cost": 20419.6
  },
  {
   "id": "b8_hybrid_p2d3",
   "budget": 8,
   "streams": 2,
   "per_stream": 4,
   "cost": 24411.5
  },
  {
   "id": "b8_iterative",
   "budget": 8,
   "streams": 1,
   "per_stream": 8,
   "cost": 26430.9
  },
  {
   "id": "b16_hybrid_p8d1",
   "budget": 16,
   "streams": 8,
   "per_stream": 2,
   "cost": 40841.3
  },
  {
   "id": "b16_hybrid_p4d3",
   "budget": 16,
   "streams": 4,
   "per_stream": 4,
   "cost": 48823.8
  },
  {
   "id": "b16_hybrid_p2d7",
   "budget": 16,
   "streams": 2,
   "per_stream": 8,
   "cost": 52863.0
  },
  {
   "id": "b16_iterative",
   "budget": 16,
   "streams": 1,
   "per_stream": 16,
   "cost": 54977.1
  }
 ],
 "examples": [
  {
   "prompt_id": "hsap_c69db10982c788d86ec2",
   "prompt": "A tiny chicken stands near a cow.",
   "k": 1,
   "scores": {
    "b4_iterative": 0.2625,
    "b4_hybrid_p2d1": 0.2125,
    "b16_hybrid_p2d7": 0.6,
    "b8_hybrid_p4d1": 0.2,
    "b16_hybrid_p8d1": 0.85,
    "b16_iterative": 0.625,
    "b8_iterative": 0.575,
    "b8_hybrid_p2d3": 0.2625,
    "b16_hybrid_p4d3": 0.9125
   },
   "chosen": "b16_hybrid_p8d1"
  },
  {
   "prompt_id": "hsap_6f3ba7f0932a89efc09d",
   "prompt": "Two pink cows with a glass texture stand near four square-shaped pizzas with a metallic texture.",
   "k": 7,
   "scores": {
    "b4_iterative": 0.35,
    "b4_hybrid_p2d1": 0.125,
    "b8_hybrid_p4d1": 0.25,
    "b16_hybrid_p2d7": 0.55,
    "b16_iterative": 0.675,
    "b16_hybrid_p8d1": 0.8,
    "b8_iterative": 0.4875,
    "b8_hybrid_p2d3": 0.2625,
    "b16_hybrid_p4d3": 1.0
   },
   "chosen": "b16_hybrid_p4d3"
  },
  {
   "prompt_id": "hsap_44715c2acd0b538423f1",
   "prompt": "The image contains a house with three oranges inside it.",
   "k": 3,
   "scores": {
    "b4_iterative": 0.175,
    "b4_hybrid_p2d1": 0.3875,
    "b16_iterative": 0.3375,
    "b16_hybrid_p2d7": 0.8125,
    "b16_hybrid_p8d1": 0.7625,
    "b8_hybrid_p4d1": 0.275,
    "b8_iterative": 0.6625,
    "b8_hybrid_p2d3": 0.2625,
    "b16_hybrid_p4d3": 0.825
   },
   "chosen": "b8_iterative"
  },
  {
   "prompt_id": "hsap_80622921350433e70f29",
   "prompt": "The image shows three blue, heart-shaped, glass-textured chairs on top of a table.",
   "k": 5,
   "scores": {
    "b4_iterative": 0.35,
    "b4_hybrid_p2d1": 0.2125,
    "b16_hybrid_p2d7": 0.5125,
    "b8_hybrid_p4d1": 0.375,
    "b16_iterative": 0.675,
    "b16_hybrid_p8d1": 0.8875,
    "b8_iterative": 0.3125,
    "b8_hybrid_p2d3": 0.2625,
    "b16_hybrid_p4d3": 0.9125
   },
   "chosen": "b16_hybrid_p8d1"
  },
  {
   "prompt_id": "hsap_ef77b4eb4cefe236d1a0",
   "prompt": "A graffiti-style image shows a huge, white pine tree, a table near it, a zebra standing beside a rock.",
   "k": 6,
   "scores": {
    "b4_iterative": 0.175,
    "b4_hybrid_p2d1": 0.3,
    "b16_iterative": 0.6,
    "b16_hybrid_p2d7": 0.55,
    "b8_hybrid_p4d1": 0.2375,
    "b16_hybrid_p8d1": 0.8,
    "b8_iterative": 0.575,
    "b8_hybrid_p2d3": 0.2625,
    "b16_hybrid_p4d3": 1.0
   },
   "chosen": "b16_hybrid_p4d3"
  }
 ]
};
