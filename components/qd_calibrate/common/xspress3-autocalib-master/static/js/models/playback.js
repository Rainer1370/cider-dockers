define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'file',
		url: '/server/playback',
	})



})