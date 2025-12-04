define(['backbone', 'models/streamtypes'], function(Backbone, StreamTypes) {

	return Backbone.Collection.extend({
		model: StreamTypes,
		url: '/scope/types',
	})



})